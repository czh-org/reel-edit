"""Exercise the actual MCP payloads against a small, offline Resolve double."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from test_gate import fixture

SKILLS = Path(__file__).resolve().parents[1] / "skills"
PREPARE = SKILLS / "reel-edit/scripts/prepare.py"
READBACK = SKILLS / "reel-review/scripts/readback.py"


def run_payload(code, resolve):
    scope = {"resolve": resolve}
    exec(code, scope)
    return scope["result"]


class Assembly(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = fixture()
        self.plan["shots"][0]["zoom"] = 1.1
        self.review = dict(schema=1, project="demo", sku="A", ranges=[
            dict(sha256=hashlib.sha256(b"take").hexdigest(), source_frames=90, source_fps=30,
                 in_frame=15, out_frame=75, decision="approved", reviewer="test", reason="fixture")])
        self.resolve = Mock()
        self.manager = self.resolve.GetProjectManager.return_value
        self.manager.GetCurrentProjectLibrary.return_value = dict(ProjectLibraryType="Disk",
                                                                  ProjectLibraryName="demo-library")
        self.project = self.manager.GetCurrentProject.return_value
        self.project.GetName.return_value = "demo"
        self.project.GetUniqueId.return_value = "original"
        self.project.IsRenderingInProgress.return_value = False
        self.pool = self.project.GetMediaPool.return_value
        folder = self.pool.GetRootFolder.return_value
        folder.GetSubFolderList.return_value = []
        self.clips = []
        for name in ("take", "voice", "music"):
            path = self.root / name
            path.write_bytes(name.encode())
            clip = Mock()
            clip.GetClipProperty.return_value = str(path)
            self.clips.append(clip)
        folder.GetClipList.return_value = self.clips
        self.timelines = []
        self.project.GetTimelineByIndex.side_effect = lambda i: self.timelines[i - 1]
        self.project.GetTimelineCount.side_effect = lambda: len(self.timelines)
        self.project.GetCurrentTimeline.side_effect = lambda: self.active
        self.project.SetCurrentTimeline.side_effect = self.activate
        self.pool.CreateEmptyTimeline.side_effect = self.create
        self.pool.AppendToTimeline.side_effect = self.append
        self.old = self.create("cut_v01")
        self.activate(self.old)
        self.snapshot = run_payload(READBACK.read_text(), self.resolve)
        self.assertFalse(self.pool.AppendToTimeline.called or self.project.SetCurrentTimeline.called)

    def activate(self, timeline):
        self.active = timeline
        return True

    def create(self, name):
        timeline = Mock()
        timeline.GetName.return_value = name
        timeline.GetUniqueId.return_value = "id-" + name
        tracks = {"audio": [[]], "video": [[]], "subtitle": []}
        timeline.GetTrackCount.side_effect = lambda kind: len(tracks[kind])
        timeline.GetItemListInTrack.side_effect = lambda kind, n: tracks[kind][n - 1]
        timeline.AddTrack.side_effect = lambda kind, layout: tracks[kind].append([]) or True
        timeline.GetTrackName.side_effect = lambda kind, n: kind + str(n)
        timeline.GetIsTrackEnabled.return_value = True
        timeline.GetStartFrame.return_value = 108000
        timeline.GetEndFrame.return_value = 108000
        settings = dict(timelineFrameRate="25", timelineResolutionWidth="640", timelineResolutionHeight="360")
        timeline.SetSettings.side_effect = lambda data: settings.update(data) or True
        timeline.GetSettings.return_value = settings
        self.timelines.append(timeline)
        return timeline

    def append(self, specs):
        spec, = specs
        kind = "audio" if spec.get("mediaType") == 2 else "video"
        item = Mock()
        item.GetMediaPoolItem.return_value = spec["mediaPoolItem"]
        item.GetStart.return_value = spec["recordFrame"]
        item.GetSourceStartFrame.return_value = spec.get("startFrame", 0)
        item.GetSourceEndFrame.return_value = spec.get("endFrame", 60)
        item.GetEnd.return_value = item.GetStart() + item.GetSourceEndFrame() - item.GetSourceStartFrame()
        self.active.GetEndFrame.return_value = max(self.active.GetEndFrame(), item.GetEnd())
        self.active.GetItemListInTrack(kind, spec["trackIndex"]).append(item)
        return [item]

    def prepare(self, success=True):
        for key, data in (("snapshot", self.snapshot), ("plan", self.plan), ("review", self.review)):
            (self.root / key).write_text(json.dumps(data))
        args = [sys.executable, PREPARE, self.plan["profile"], "plan", "--snapshot", "snapshot",
                "--width", "1080", "--height", "1920", "--media-root", "."]
        if "sku" in self.plan:
            args.extend(["--reviews", "review"])
        if "vo_frames" in self.plan:
            args.extend(["--voice", "voice", "--music", "music"])
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        if not success:
            self.assertFalse(result.stdout)
        return result.stdout

    def test_readback_assembly_and_retry(self):
        code = self.prepare()
        result = run_payload(code, self.resolve)
        self.assertEqual(result["stage"], "assembly")
        state = run_payload(READBACK.read_text().replace("DETAIL = False", "DETAIL = True"), self.resolve)
        self.assertEqual((state["frames"], state["width"], state["height"]), (60, "1080", "1920"))
        for key in ("video1", "audio1", "audio2"):
            item, = state["tracks"][key]["items"]
            self.assertEqual((item["start"], item["end"]), (0, 60))
        video, = state["tracks"]["video1"]["items"]
        self.assertEqual((video["path"], video["source_in"], video["source_out"]),
                         (str(self.root / "take"), 15, 75))
        self.active.GetItemListInTrack("video", 1)[0].SetProperties.assert_called_once_with(
            {"ZoomX": 1.1, "ZoomY": 1.1})
        self.assertEqual(self.old.GetItemListInTrack("video", 1), [])
        with self.assertRaises(ValueError):
            run_payload(code, self.resolve)
        self.pool.CreateEmptyTimeline.assert_called_once_with("cut_v02")

    def test_sync_preserves_source_audio(self):
        p = self.plan
        for key in ("vo_frames", "music_frames", "voice_review", "overlay", "expected_overlay",
                    "overlay_spoken", "sku", "reference"):
            del p[key]
        p.update(profile="editorial/interview@1", audio="sync", sync_review=True,
                 meaning_review=True, sync_frames=60)
        del p["shots"][0]["sku"], p["captions"][0]["speech"]
        run_payload(self.prepare(), self.resolve)
        self.assertNotIn("mediaType", self.pool.AppendToTimeline.call_args.args[0][0])

    def test_no_payload_for_rejected_shot_or_missing_source(self):
        self.review["ranges"][0]["decision"] = "rejected"
        self.prepare(False)
        self.review["ranges"][0]["decision"] = "approved"
        (self.root / "take").unlink()
        self.prepare(False)

    def test_fail_before_creation(self):
        code = self.prepare()
        self.project.GetUniqueId.return_value = "other"
        with self.assertRaisesRegex(ValueError, "project"):
            run_payload(code, self.resolve)
        self.project.GetUniqueId.return_value = "original"
        self.project.IsRenderingInProgress.return_value = True
        with self.assertRaisesRegex(ValueError, "busy"):
            run_payload(code, self.resolve)
        self.project.IsRenderingInProgress.return_value = False
        self.clips.append(self.clips[0])
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            run_payload(code, self.resolve)
        self.clips.pop()
        self.clips.pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            run_payload(code, self.resolve)
        self.create("CUT_different_V02")
        self.plan["existing"].append("CUT_different_V02")
        self.snapshot = run_payload(READBACK.read_text(), self.resolve)
        with self.assertRaisesRegex(ValueError, "Revision"):
            run_payload(self.prepare(), self.resolve)
        self.pool.CreateEmptyTimeline.assert_not_called()

    def test_selection_change_stops_append_to_wrong_timeline(self):
        code = self.prepare()

        def interrupt(specs):
            items = self.append(specs)
            self.activate(self.old)
            return items

        self.pool.AppendToTimeline.side_effect = interrupt
        with self.assertRaisesRegex(ValueError, "Active timeline changed"):
            run_payload(code, self.resolve)
        self.assertEqual(self.pool.AppendToTimeline.call_count, 1)
        self.assertFalse(self.old.GetItemListInTrack("audio", 1))

    def test_named_review_does_not_switch_selection(self):
        self.create("other")
        readback = READBACK.read_text().replace("TARGET = None", 'TARGET = "other"')
        state = run_payload(readback, self.resolve)
        self.assertEqual((state["timeline"], state["active"]), ("other", "cut_v01"))
        self.project.SetCurrentTimeline.assert_not_called()
        with self.assertRaises(ValueError):
            run_payload(readback.replace('"other"', '"unknown"'), self.resolve)

    def test_failure_retains_partial_timeline(self):
        code = self.prepare()
        self.pool.AppendToTimeline.side_effect = lambda specs: []
        with self.assertRaisesRegex(ValueError, "insert"):
            run_payload(code, self.resolve)
        self.assertEqual(len(self.timelines), 2)
        self.pool.DeleteTimelines.assert_not_called()
