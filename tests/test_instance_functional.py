"""Testaa profiilien, lähteiden, polkujen ja suojattujen asetusten validointi."""
import json, tempfile, unittest
from pathlib import Path
from scripts.validate_instance_functional import validate

class FunctionalTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); base=Path(self.tmp.name); self.i=base/"instance"; self.s=base/"software"
  for f in ("config/task-types","config/profiles","config/topics","config/maintenance-tasks","config/production-tasks","data/sources","docs/task-types","docs/profiles","docs/topics","docs/production-tasks"): (self.i/f).mkdir(parents=True,exist_ok=True)
  (self.s/"schemas/configuration/task-type-config").mkdir(parents=True)
  self.put(self.i/"config/instance.json",{"timezone":"Europe/Helsinki","queue_policy":{"fairness":{"max_consecutive_same_class":2},"atomic_write":{"max_conflict_retries":3},"check_interval_minutes":15}})
  self.put(self.i/"data/sources/registry.json",{"sources":[{"id":"src","channels":[{"channel_id":"web"}]}]})
  self.put(self.i/"config/task-types/news.json",{"id":"news","instruction":"docs/task-types/news.md","config_schema":{"repository":"software","path":"schemas/configuration/task-type-config/news.schema.json"},"defaults":{"scope":"global"},"overridable_paths":["/scope","/terms"],"default_sources":[],"required_sources":[],"execution_policy":{"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}}})
  self.put(self.s/"schemas/configuration/task-type-config/news.schema.json",{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","additionalProperties":False,"required":["scope","terms"],"properties":{"scope":{"type":"string"},"terms":{"type":"array","items":{"type":"string"}}}})
  self.put(self.i/"config/profiles/general.json",{"id":"general","task_type":"news","settings":{"scope":"regional"},"instruction":"docs/profiles/general.md"})
  self.put(self.i/"config/topics/topic.json",{"topic_id":"topic","tracking_id":"77cf6e4d-c78e-40b7-9031-c269aca1e1e0","task_type":"news","profiles":["general"],"settings":{"terms":["x"]},"source_registry":{"repository":"instance","path":"data/sources/registry.json"},"source_selection":{"entries":[{"source_id":"src","channel_id":"web"}]},"instruction":"docs/topics/topic.md"})
  for f in ("docs/task-types/news.md","docs/profiles/general.md","docs/topics/topic.md"): (self.i/f).write_text("# Example")
  self.revs={"software":"a"*40,"instance":"b"*40}
 def tearDown(self): self.tmp.cleanup()
 def put(self,p,d): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(d),encoding="utf-8")

 def add_production_task(self):
  self.put(self.i/"config/task-types/research.json",{
   "schema_version":"2.0.0","id":"research","description":"Research task",
   "config_schema":{"repository":"software","path":"schemas/configuration/task-type-config/research.schema.json"},
   "defaults":{},"overridable_paths":["/question","/scope"],
   "processing":{"purpose":"research","period_requirement":"optional"},
   "default_sources":[],"required_sources":[],"instruction":"docs/task-types/research.md",
   "execution_policy":{"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}}
  })
  self.put(self.s/"schemas/configuration/task-type-config/research.schema.json",{
   "$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","additionalProperties":False,
   "required":["question"],"properties":{"question":{"type":"string","minLength":1},"scope":{"type":"string"}}
  })
  self.put(self.i/"docs/task-types/research.md","# Research")
  self.put(self.i/"docs/production-tasks/example-research.md","# Production")
  self.put(self.i/"config/production-tasks/example-research.json",{
   "schema_version":"1.0.0","production_task_id":"6a4e7e7c-6e25-4b2d-8a2c-2a7d6a5e9f31",
   "description":"Example production task","enabled":False,"task_type":"research",
   "profiles":[],"settings":{"question":"A research question"},"inputs":[],
   "publication_targets":[{"id":"research-html","format":"html","enabled":False,"settings":{}},{"id":"research-rss","format":"rss","enabled":False,"settings":{}}],
   "instruction":"docs/production-tasks/example-research.md","execution":{"mode":"manual"},
   "execution_policy":{"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}}
  })

 def test_production_task_without_topic_or_period_is_valid(self):
  self.add_production_task()
  self.assertEqual(validate(self.i,self.s,self.revs),[])

 def test_production_task_requires_v2_task_type(self):
  self.add_production_task()
  p=self.i/"config/task-types/research.json"; d=json.loads(p.read_text()); d["schema_version"]="1.0.0"; self.put(p,d)
  self.assertTrue(any("versiota 2.0.0" in e for e in validate(self.i,self.s,self.revs)))

 def test_production_task_rejects_missing_input_file(self):
  self.add_production_task()
  p=self.i/"config/production-tasks/example-research.json"; d=json.loads(p.read_text())
  d["inputs"]=[{"id":"source-data","kind":"dataset","repository":"instance","path":"data/missing.json"}]; self.put(p,d)
  self.assertTrue(any("syötetiedostoa ei löydy" in e for e in validate(self.i,self.s,self.revs)))

 def test_valid(self): self.assertEqual(validate(self.i,self.s,self.revs),[])
 def test_missing_profile(self):
  p=self.i/"config/topics/topic.json"; d=json.loads(p.read_text()); d["profiles"]=["missing"]; self.put(p,d)
  self.assertTrue(any("missing_reference" in e for e in validate(self.i,self.s,self.revs)))
 def test_missing_source_and_channel(self):
  p=self.i/"config/topics/topic.json"; d=json.loads(p.read_text()); d["source_selection"]["entries"]=[{"source_id":"absent"},{"source_id":"src","channel_id":"bad"}]; self.put(p,d)
  errors=validate(self.i,self.s,self.revs); self.assertTrue(any("source_id" in e for e in errors)); self.assertTrue(any("channel_id" in e for e in errors))
 def test_protected_override(self):
  p=self.i/"config/topics/topic.json"; d=json.loads(p.read_text()); d["settings"]["secret"]=True; self.put(p,d)
  self.assertTrue(any("protected_override" in e for e in validate(self.i,self.s,self.revs)))

 def valid_tracking_task(self):
  return {"schema_version":"1.0.0","task_class":"tracking","run_id":"20261130-120000-p0200-topic-news",
          "software_revision":"a"*40,"instance_revision":"b"*40,
          "issued_at":"2026-11-30T12:00:00+02:00","deadline_at":"2026-11-30T13:00:00+02:00",
          "inputs":[],"instructions":[{"id":"task-type-guide","repository":"instance","path":"docs/task-types/news.md","revision":"b"*40},{"id":"topic-guide","repository":"instance","path":"docs/topics/topic.md","revision":"b"*40}],
          "resolved_config":{"timezone":"Europe/Helsinki","scope":"regional","terms":["x"],"execution_policy":{"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}}},
          "tracking_id":"77cf6e4d-c78e-40b7-9031-c269aca1e1e0","topic_id":"topic","task_type":"news",
          "period":{"from":"2026-11-30T12:00:00+02:00","to":None},
          "history":{"repository":"instance","path":"feeds/topic/news.xml","revision":"b"*40},
          "profiles":[{"id":"general","repository":"instance","path":"config/profiles/general.json","revision":"b"*40}],"scheduled_due_at":"2026-11-30T12:00:00+02:00"}

 def test_task_snapshot_must_match_profile_and_topic_merge(self):
  task=self.valid_tracking_task(); task["resolved_config"]["scope"]="wrong"
  task_path=self.i/"data/tehtava.json"; self.put(task_path,task)
  errors=validate(self.i,self.s,self.revs)
  self.assertTrue(any("merge_mismatch" in e for e in errors))

 def test_task_input_path_must_stay_inside_its_repository(self):
  task=self.valid_tracking_task()
  task["inputs"]=[{"id":"bad","kind":"source_registry","repository":"instance","path":"../../outside.json","revision":"b"*40}]
  task_path=self.i/"data/tehtava.json"; self.put(task_path,task)
  errors=validate(self.i,self.s,self.revs)
  self.assertTrue(any("missing_file" in e for e in errors))

 def test_bad_revision_manifest(self): self.assertTrue(validate(self.i,self.s,{"software":"bad","instance":"b"*40}))
 def test_path_escape(self):
  p=self.i/"config/topics/topic.json"; d=json.loads(p.read_text()); d["instruction"]="../../escape.md"; self.put(p,d)
  self.assertTrue(any("missing_file" in e for e in validate(self.i,self.s,self.revs)))

if __name__=="__main__": unittest.main()
