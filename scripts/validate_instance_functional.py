"""Tarkista instanssin määritysten ja tehtäväaineistojen väliset suhteet.

JSON Schema tarkistaa yksittäisen tiedoston rakenteen. Tämä erillinen,
vain lukeva tarkistin tarkistaa viittausten olemassaolon, soveltuvuuden,
revisiot ja määritysten yhdistämisjärjestyksen. Se ei korjaa aineistoa.
"""
from __future__ import annotations
import argparse, copy, json, sys
from datetime import datetime
from pathlib import Path
from typing import Any

def read(path: Path) -> Any:
    try: return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e: raise ValueError(f"virheellinen JSON rivillä {e.lineno}, sarakkeessa {e.colno}: {e.msg}") from e

def safe(root: Path, relative: Any) -> Path | None:
    if not isinstance(relative, str): return None
    candidate=(root/relative).resolve()
    try: candidate.relative_to(root.resolve())
    except ValueError: return None
    return candidate if candidate.is_file() else None

def files(root: Path, folder: str, errors: list[str], key: str) -> dict[str, tuple[Path,dict]]:
    found={}
    directory=root/folder
    if not directory.exists(): return found
    for p in sorted(directory.glob("*.json")):
        try: d=read(p)
        except (OSError,ValueError) as e: errors.append(f"{p} | <juuri> | json | {e}"); continue
        if not isinstance(d,dict) or not isinstance(d.get(key),str):
            errors.append(f"{p} | {key} | required | määrityksen tunniste puuttuu"); continue
        if d[key] in found: errors.append(f"{p} | {key} | duplicate | tunniste esiintyy useammin kuin kerran")
        else: found[d[key]]=(p,d)
    return found

def leaves(value: Any, prefix="") -> list[str]:
    if isinstance(value,dict):
        return [p for k,v in value.items() for p in leaves(v,prefix+"/"+str(k).replace("~","~0").replace("/","~1"))] or ([prefix] if prefix else [])
    return [prefix]

def merge(a: dict,b: dict) -> dict:
    out=copy.deepcopy(a)
    for k,v in b.items(): out[k]=merge(out[k],v) if isinstance(v,dict) and isinstance(out.get(k),dict) else copy.deepcopy(v)
    return out

def stamp(value: Any):
    if not isinstance(value,str): return None
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
        return d if d.tzinfo else None
    except ValueError: return None

def validate(instance_root: Path, software_root: Path, revisions=None, task_path=None, delivery_path=None, run_path=None) -> list[str]:
    errors=[]
    types=files(instance_root,"config/task-types",errors,"id")
    profiles=files(instance_root,"config/profiles",errors,"id")
    topics=files(instance_root,"config/topics",errors,"topic_id")
    maint=files(instance_root,"config/maintenance-tasks",errors,"maintenance_task_id")
    regpath=instance_root/"data/sources/registry.json"
    try:
        if not regpath.exists():
            errors.append(f"{regpath} | <juuri> | missing_file | instanssin lähderekisteri puuttuu")
        registry=read(regpath) if regpath.exists() else {"sources":[]}
    except (OSError,ValueError) as e:
        registry={"sources":[]}
        errors.append(f"{regpath} | <juuri> | json | {e}")
    sources={s.get("id"):s for s in registry.get("sources",[]) if isinstance(s,dict) and isinstance(s.get("id"),str)}
    channels={(sid,c.get("channel_id")) for sid,s in sources.items() for c in s.get("channels",[]) if isinstance(c,dict)}
    def instruction(p,d):
        v=d.get("instruction")
        if not isinstance(v,str) or safe(instance_root,v) is None: errors.append(f"{p} | instruction | missing_file | ohjetiedosto puuttuu instanssirevisiosta: {v}")
    def refs(p,field,items):
        for i,r in enumerate(items if isinstance(items,list) else []):
            if not isinstance(r,dict): continue
            sid=r.get("source_id"); cid=r.get("channel_id")
            if sid not in sources: errors.append(f"{p} | {field}[{i}].source_id | missing_reference | lähdettä '{sid}' ei löydy samasta lähderekisteristä")
            elif cid is not None and (sid,cid) not in channels: errors.append(f"{p} | {field}[{i}].channel_id | missing_reference | sisältökanavaa '{cid}' ei löydy lähteeltä '{sid}'")
    for tid,(p,d) in types.items():
        instruction(p,d); cr=d.get("config_schema",{})
        if cr.get("repository")!="software" or safe(software_root,cr.get("path")) is None:
            errors.append(f"{p} | config_schema.path | missing_file | tehtävätyypin asetusskeemaa ei löydy ohjelmistorevisiosta")
        refs(p,"default_sources",d.get("default_sources",[])); refs(p,"required_sources",d.get("required_sources",[]))
    for pid,(p,d) in profiles.items():
        instruction(p,d)
        if d.get("task_type") not in types: errors.append(f"{p} | task_type | missing_reference | tehtävätyyppiä '{d.get('task_type')}' ei löydy")
    for topic_id,(p,d) in topics.items():
        instruction(p,d); tid=d.get("task_type"); type_entry=types.get(tid)
        if not type_entry: errors.append(f"{p} | task_type | missing_reference | tehtävätyyppiä '{tid}' ei löydy"); continue
        task_type=type_entry[1]; profiles_in_order=d.get("profiles",[])
        for i,pid in enumerate(profiles_in_order):
            entry=profiles.get(pid)
            if not entry: errors.append(f"{p} | profiles[{i}] | missing_reference | profiilia '{pid}' ei löydy")
            elif entry[1].get("task_type")!=tid: errors.append(f"{p} | profiles[{i}] | incompatible_reference | profiili '{pid}' kuuluu eri tehtävätyyppiin")
        sr=d.get("source_registry",{})
        if sr.get("repository")!="instance" or sr.get("path")!="data/sources/registry.json":
            errors.append(f"{p} | source_registry | revision_mismatch | lähderekisterin on oltava saman instanssirevision rekisteri")
        refs(p,"source_selection.entries",d.get("source_selection",{}).get("entries",[]))
        allowed=set(task_type.get("overridable_paths",[])); merged=copy.deepcopy(task_type.get("defaults",{}))
        for pid in profiles_in_order:
            entry=profiles.get(pid)
            if not entry: continue
            settings=entry[1].get("settings",{})
            for path in leaves(settings):
                if path not in allowed: errors.append(f"{entry[0]} | settings{path} | protected_override | profiilin ylikirjoitus ei ole sallittu")
            merged=merge(merged,settings)
        settings=d.get("settings",{})
        for path in leaves(settings):
            if path not in allowed: errors.append(f"{p} | settings{path} | protected_override | aiheen ylikirjoitus ei ole sallittu")
        merged=merge(merged,settings)
        config_ref=task_type.get("config_schema",{}); schema_path=safe(software_root,config_ref.get("path"))
        if schema_path:
            try:
                from jsonschema import Draft202012Validator, FormatChecker
                sc=read(schema_path); Draft202012Validator.check_schema(sc)
                for e in Draft202012Validator(sc,format_checker=FormatChecker()).iter_errors(merged):
                    fld=".".join(str(x) for x in e.absolute_path) or "<juuri>"
                    errors.append(f"{p} | resolved_config.{fld} | {e.validator} | yhdistetty määritys ei vastaa asetusskeemaa: {e.message}")
            except Exception as e: errors.append(f"{p} | config_schema | schema | asetusskeeman tarkistus epäonnistui: {e}")
    for mid,(p,d) in maint.items():
        instruction(p,d); trig=d.get("trigger",{})
        if trig.get("mode")=="scheduled" and not trig.get("schedule"): errors.append(f"{p} | trigger.schedule | required | ajastetulta tehtävältä puuttuu schedule")
        if trig.get("mode")=="event" and not trig.get("event_type"): errors.append(f"{p} | trigger.event_type | required | tapahtumatehtävältä puuttuu event_type")
        settings=d.get("settings",{})
        if settings.get("activity_level")=="advisory" and settings.get("allowed_actions"): errors.append(f"{p} | settings.allowed_actions | protected_setting | advisory-tasolla muutostoimia ei sallita")
    if revisions is not None:
        for key in ("software","instance"):
            v=revisions.get(key)
            if not isinstance(v,str) or len(v)!=40 or any(c not in "0123456789abcdef" for c in v):
                errors.append(f"<revisions> | {key} | revision | muuttumaton 40-merkkinen commit-SHA puuttuu tai on virheellinen")
    if task_path:
        try:
            task=read(task_path)
            for key,field in (("software","software_revision"),("instance","instance_revision")):
                if revisions and revisions.get(key) and task.get(field)!=revisions[key]:
                    errors.append(f"{task_path} | {field} | revision_mismatch | tehtäväpyynnön revisio ei vastaa tarkistettavaa checkoutia")
            issued,deadline=stamp(task.get("issued_at")),stamp(task.get("deadline_at"))
            if issued and deadline and deadline<issued:
                errors.append(f"{task_path} | deadline_at | time_order | määräaika on ennen tehtävän muodostamista")
            # Jokainen tehtäväpyynnön tiedostoviittaus ratkaistaan ilmoitetusta repositoriosta.
            for field in ("inputs","instructions"):
                for index,reference in enumerate(task.get(field,[])):
                    if not isinstance(reference,dict): continue
                    repository=reference.get("repository")
                    root=software_root if repository=="software" else instance_root if repository=="instance" else None
                    if root is None:
                        errors.append(f"{task_path} | {field}[{index}].repository | repository | viittauksen repositorio ei ole software tai instance")
                        continue
                    if safe(root,reference.get("path")) is None:
                        errors.append(f"{task_path} | {field}[{index}].path | missing_file | tiedostoa ei löydy ilmoitetusta repositoriosta ja revisiosta")
                    revision=reference.get("revision")
                    if revision and revisions and revision!=revisions.get(repository):
                        errors.append(f"{task_path} | {field}[{index}].revision | revision_mismatch | tiedostoviittaus ei osoita tarkistettavaan muuttumattomaan revisioon")
                    if field=="inputs" and reference.get("kind")=="source_registry" and (repository!="instance" or reference.get("path")!="data/sources/registry.json"):
                        errors.append(f"{task_path} | inputs[{index}] | revision_mismatch | lähderekisterin on oltava tehtävän instanssirevisiossa")
            if task.get("task_class")=="tracking":
                entry=topics.get(task.get("topic_id"))
                if not entry:
                    errors.append(f"{task_path} | topic_id | missing_reference | aihetta ei löydy instanssirevisiosta")
                else:
                    topic=entry[1]
                    if task.get("tracking_id")!=topic.get("tracking_id") or task.get("task_type")!=topic.get("task_type"):
                        errors.append(f"{task_path} | tracking_id/task_type | incompatible_reference | tehtävä ei vastaa aihemääritystä")
                    task_profiles=task.get("profiles",[])
                    if [x.get("id") for x in task_profiles]!=topic.get("profiles",[]):
                        errors.append(f"{task_path} | profiles | merge_order | tehtävän profiilit tai niiden järjestys eivät vastaa aihemääritystä")
                    for index,profile_ref in enumerate(task_profiles):
                        profile_entry=profiles.get(profile_ref.get("id"))
                        if not profile_entry: continue
                        expected_path=profile_entry[0].relative_to(instance_root).as_posix()
                        if profile_ref.get("repository")!="instance" or profile_ref.get("path")!=expected_path:
                            errors.append(f"{task_path} | profiles[{index}] | repository_mismatch | profiiliviittaus ei osoita instanssin oikeaan tiedostoon")
                        if profile_ref.get("revision") and revisions and profile_ref.get("revision")!=revisions.get("instance"):
                            errors.append(f"{task_path} | profiles[{index}].revision | revision_mismatch | profiili ei ole tehtävän instanssirevisiossa")
                    task_type=types.get(task.get("task_type"))
                    if task_type:
                        merged=copy.deepcopy(task_type[1].get("defaults",{}))
                        for profile_ref in task_profiles:
                            profile_entry=profiles.get(profile_ref.get("id"))
                            if profile_entry:
                                merged=merge(merged,profile_entry[1].get("settings",{}))
                        merged=merge(merged,topic.get("settings",{}))
                        if task.get("resolved_config")!=merged:
                            errors.append(f"{task_path} | resolved_config | merge_mismatch | snapshot ei vastaa oletusten, järjestettyjen profiilien ja aiheen asetusten yhdistämistulosta")
                        from jsonschema import Draft202012Validator,FormatChecker
                        ref=task_type[1].get("config_schema",{})
                        sp=safe(software_root,ref.get("path"))
                        if sp:
                            sc=read(sp)
                            for e in Draft202012Validator(sc,format_checker=FormatChecker()).iter_errors(task.get("resolved_config")):
                                fld=".".join(str(x) for x in e.absolute_path) or "<juuri>"
                                errors.append(f"{task_path} | resolved_config.{fld} | {e.validator} | tehtävän asetussnapshot ei kelpaa: {e.message}")
                    period=task.get("period",{}); start,end=stamp(period.get("from")),stamp(period.get("to"))
                    if start and end and end<start:
                        errors.append(f"{task_path} | period.to | time_order | seurantajakson loppu on ennen alkua")
            elif task.get("task_class")=="maintenance":
                entry=maint.get(task.get("maintenance_task_id"))
                if not entry:
                    errors.append(f"{task_path} | maintenance_task_id | missing_reference | ylläpitotehtävää ei löydy")
                elif entry[1].get("maintenance_type_id")!=task.get("maintenance_type_id") or entry[1].get("scope")!=task.get("scope") or entry[1].get("trigger")!=task.get("trigger"):
                    errors.append(f"{task_path} | scope/trigger | incompatible_reference | tehtävä ei vastaa ylläpitomääritystä")
                elif task.get("resolved_config")!=entry[1].get("settings"):
                    errors.append(f"{task_path} | resolved_config | merge_mismatch | ylläpitotehtävän asetussnapshot ei vastaa instanssimääritystä")
        except Exception as e:
            errors.append(f"{task_path} | <juuri> | task | tehtäväpyynnön tarkistus epäonnistui: {e}")
    if delivery_path and task_path:
        try:
            task,delivery=read(task_path),read(delivery_path)
            fields=["task_class","run_id","software_revision","instance_revision"]
            fields += ["tracking_id","topic_id","task_type","period"] if task.get("task_class")=="tracking" else ["maintenance_task_id","maintenance_type_id","scope","trigger"]
            for field in fields:
                if task.get(field)!=delivery.get(field):
                    errors.append(f"{delivery_path} | {field} | task_mismatch | toimitus ei vastaa alkuperäistä tehtäväpyyntöä")
        except Exception as e:
            errors.append(f"{delivery_path} | <juuri> | delivery | toimituksen tarkistus epäonnistui: {e}")
    if run_path and task_path:
        try:
            task,run=read(task_path),read(run_path)
            for field in ("task_class","run_id","software_revision","instance_revision"):
                if task.get(field)!=run.get(field):
                    errors.append(f"{run_path} | {field} | task_mismatch | ajotietue ei vastaa tehtäväpyyntöä")
            expected_task=({key:task.get(key) for key in ("tracking_id","topic_id","task_type")} if task.get("task_class")=="tracking"
                           else {key:task.get(key) for key in ("maintenance_task_id","maintenance_type_id","scope")})
            if run.get("task")!=expected_task:
                errors.append(f"{run_path} | task | task_mismatch | kanonisen ajotietueen tehtäväobjekti ei vastaa tehtäväpyyntöä")
        except Exception as e:
            errors.append(f"{run_path} | <juuri> | run | ajotietueen tarkistus epäonnistui: {e}")
    return errors

def main():
    parser=argparse.ArgumentParser(description="Tarkista määritysten ja aineistojen väliset viittaukset.")
    parser.add_argument("--instance-root",type=Path,required=True)
    parser.add_argument("--software-root",type=Path,default=Path("."))
    parser.add_argument("--revisions",type=Path)
    parser.add_argument("--task",type=Path)
    parser.add_argument("--delivery",type=Path)
    parser.add_argument("--run",type=Path)
    args=parser.parse_args(); revisions=None
    if args.revisions:
        try: revisions=read(args.revisions)
        except Exception as e: print(f"Virhe: revisiotiedoston lukeminen epäonnistui: {e}",file=sys.stderr); return 1
    errors=validate(args.instance_root,args.software_root,revisions,args.task,args.delivery,args.run)
    if errors:
        for e in errors: print(f"Virhe: {e}",file=sys.stderr)
        print(f"Toiminnallinen validointi epäonnistui: {len(errors)} virhettä.",file=sys.stderr); return 1
    print("Instanssin määritysten ja aineistojen toiminnallinen validointi onnistui."); return 0

if __name__=="__main__": raise SystemExit(main())
