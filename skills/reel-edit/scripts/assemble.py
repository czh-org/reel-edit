# Resolve MCP sandbox body. prepare.py supplies job as a Python data literal.
manager = resolve.GetProjectManager()


def verify_project():
    library = manager.GetCurrentProjectLibrary()
    p = manager.GetCurrentProject()
    if (library["ProjectLibraryName"] != job["library"] or library["ProjectLibraryType"] != job["kind"]
            or not p or p.GetUniqueId() != job["project_id"] or p.GetName() != job["project"]
            or p.IsRenderingInProgress() is not False):
        raise ValueError("Wrong project or busy")
    return p


def verify_inventory():
    p = verify_project()
    active = p.GetCurrentTimeline()
    names = [p.GetTimelineByIndex(i + 1).GetName() for i in range(p.GetTimelineCount())]
    if (active.GetName() if active else None) != job["active"] or sorted(names) != sorted(job["existing"]):
        raise ValueError("Timeline inventory or selection changed")
    target = job["target"].lower().split("_")
    for name in names:
        tokens = name.lower().split("_")
        if (tokens[0], tokens[-1]) == (target[0], target[-1]):
            raise ValueError("Revision already exists")
    return p


def verify_target():
    active = verify_project().GetCurrentTimeline()
    if not active or active.GetUniqueId() != target_id or active.GetName() != job["target"]:
        raise ValueError("Active timeline changed")


pool = verify_inventory().GetMediaPool()
paths = {s["path"] for s in job["shots"]} | set(job["audio"].values())
clips = {}
folders = [pool.GetRootFolder()]
while folders:
    folder = folders.pop()
    folders.extend(folder.GetSubFolderList())
    for clip in folder.GetClipList():
        path = clip.GetClipProperty("File Path")
        if path in paths:
            if path in clips:
                raise ValueError("Ambiguous media path")
            clips[path] = clip
if set(clips) != paths:
    raise ValueError("Import missing sources before assembly")

verify_inventory()
timeline = pool.CreateEmptyTimeline(job["target"])
if not timeline or timeline.GetName() != job["target"]:
    raise ValueError("Creation failed")
target_id = timeline.GetUniqueId()
if not target_id or not verify_project().SetCurrentTimeline(timeline):
    raise ValueError("Cannot activate new timeline")
verify_target()
settings = dict(useCustomSettings="1", timelineFrameRate=str(job["fps"]),
                timelineResolutionWidth=str(job["width"]), timelineResolutionHeight=str(job["height"]))
if not timeline.SetSettings(settings):
    raise ValueError("Cannot set format")
actual = timeline.GetSettings()
if any(float(actual[key]) != float(value) for key, value in settings.items()):
    raise ValueError("Format mismatch")
origin = timeline.GetStartFrame()
for shot in job["shots"]:
    spec = dict(mediaPoolItem=clips[shot["path"]], startFrame=shot["first"], endFrame=shot["stop"],
                trackIndex=1, recordFrame=origin + shot["start"])
    if 1 in job["audio"]:
        spec["mediaType"] = 1
    verify_target()
    placed = pool.AppendToTimeline([spec])
    if not placed:
        raise ValueError("Shot insert failed")
    if shot["zoom"] != 1:
        verify_target()
        if not placed[0].SetProperties(dict(ZoomX=shot["zoom"], ZoomY=shot["zoom"])):
            raise ValueError("Zoom failed")
for number, path in job["audio"].items():
    verify_target()
    for i in range(timeline.GetTrackCount("audio"), number):
        if not timeline.AddTrack("audio", "stereo"):
            raise ValueError("Cannot add audio track")
    if timeline.GetItemListInTrack("audio", number):
        raise ValueError("Audio track occupied")
    verify_target()
    if not pool.AppendToTimeline([dict(mediaPoolItem=clips[path], mediaType=2,
                                       trackIndex=number, recordFrame=origin)]):
        raise ValueError("Audio insert failed")
verify_target()
video = timeline.GetItemListInTrack("video", 1)
if len(video) != len(job["shots"]) or timeline.GetEndFrame() - origin != job["frames"]:
    raise ValueError("Unexpected length or shot count")
for item, shot in zip(video, job["shots"]):
    if (item.GetStart() - origin != shot["start"] or item.GetEnd() - origin != shot["end"]
            or item.GetMediaPoolItem().GetClipProperty("File Path") != shot["path"]):
        raise ValueError("Shot readback mismatch")
for number, path in job["audio"].items():
    items = timeline.GetItemListInTrack("audio", number)
    if (len(items) != 1 or items[0].GetStart() != origin or items[0].GetEnd() != origin + job["frames"]
            or items[0].GetMediaPoolItem().GetClipProperty("File Path") != path):
        raise ValueError("Audio readback mismatch")
result = dict(timeline=timeline.GetName(), timeline_id=target_id, shots=len(video),
              frames=job["frames"], stage="assembly", pending="titles, mix and review")
