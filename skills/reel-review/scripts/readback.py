"""Read-only Resolve MCP run_script. Choose one exact timeline or the current one."""
TARGET = None
DETAIL = False

manager = resolve.GetProjectManager()
current = manager.GetCurrentProject()
if not current:
    raise ValueError("Open the requested project")
timelines = [current.GetTimelineByIndex(i + 1) for i in range(current.GetTimelineCount())]
selected = current.GetCurrentTimeline()
if TARGET is not None:
    matches = [t for t in timelines if t.GetName() == TARGET]
    if len(matches) != 1:
        raise ValueError("Timeline not unique or missing")
    selected = matches[0]
library = manager.GetCurrentProjectLibrary()
result = dict(library=library["ProjectLibraryName"], kind=library["ProjectLibraryType"],
              project=current.GetName(), project_id=current.GetUniqueId(),
              existing=[t.GetName() for t in timelines], rendering=current.IsRenderingInProgress(),
              active=current.GetCurrentTimeline().GetName() if current.GetCurrentTimeline() else None)
if selected:
    start = selected.GetStartFrame()
    settings = selected.GetSettings()
    tracks = {}
    for kind in ("video", "audio", "subtitle"):
        for i in range(1, selected.GetTrackCount(kind) + 1):
            items = selected.GetItemListInTrack(kind, i)
            track = dict(name=selected.GetTrackName(kind, i), count=len(items),
                         enabled=selected.GetIsTrackEnabled(kind, i))
            if DETAIL:
                track["items"] = []
                for item in items:
                    entry = dict(name=item.GetName(), start=item.GetStart() - start, end=item.GetEnd() - start)
                    if kind == "video" and item.GetMediaPoolItem():
                        entry.update(path=item.GetMediaPoolItem().GetClipProperty("File Path"),
                                     source_in=item.GetSourceStartFrame(), source_out=item.GetSourceEndFrame())
                    track["items"].append(entry)
            tracks[kind + str(i)] = track
    result.update(timeline=selected.GetName(), timeline_id=selected.GetUniqueId(), tracks=tracks,
                  frames=selected.GetEndFrame() - start, fps=settings["timelineFrameRate"],
                  width=settings["timelineResolutionWidth"], height=settings["timelineResolutionHeight"])
