# Guwahati & Meghalaya NLE production — OpenCode execution brief

This is an explicitly authorized production task. Act as the execution agent, not merely a reviewer. Use the configured OpenCode MCP servers directly: premiere-pro, davinci-resolve, davinci-resolve-advanced, makemyclip-editor and obscura. Desktop Commander may be used for safe file checks and report writing. Do not duplicate direct MCP clients where OpenCode MCP tools are available.

## Project
Original source folder: C:\davinci ai
Production root: C:\davinci ai\_VideoProductionStudio
MCP production root: C:\davinci ai\_VideoProductionStudio\_MCP_Production
Premiere project: C:\davinci ai\_VideoProductionStudio\_MCP_Production\Premiere\Projects\Guwahati_Meghalaya_Travel_Collection.prproj
Resolve long project: C:\davinci ai\_VideoProductionStudio\_MCP_Production\Resolve\Longs\_mcp_gm_longs_20261115_Production_Final.drp
Resolve short project: C:\davinci ai\_VideoProductionStudio\_MCP_Production\Resolve\Shorts\_mcp_gm_shorts_20261115_Production_Final.drp
Final MP4 exports: C:\davinci ai\_VideoProductionStudio\06_Exports
Existing interchange/MakeMyClip timeline workspaces: C:\davinci ai\_VideoProductionStudio\_MCP_Production\MakeMyClip

## Existing completed state (verify rather than assume)
- MakeMyClip MCP generated 17 separate timeline workspaces: 5 long films and 12 shorts. Manifest reports 17/17 projects valid, every planned segment linked, and zero missing inputs.
- Resolve MCP created two separate native project archives: 5 long timelines and 12 vertical short timelines. The Resolve verification reports every timeline has V1 clips and an A1 soundtrack, and per-clip ASC-CDL looks applied successfully to every picture item.
- Premiere MCP imported all 17 interchange sequences into the dedicated Premiere project. The batch log reports 17 sequences and 16/16 additional imports verified after the pilot import. Premiere is currently open with this project. One earlier offline check reported IMG_2984.MOV at a workspace path; a subsequent OS check confirms both that workspace path and the original C:\davinci ai\IMG_2984.MOV exist and are hard-linked. Re-check the current live state before attempting repair.
- MP4s already exist in 06_Exports: 5 long films and 12 shorts. Do not overwrite these MP4s unless a source-backed comparison establishes a specific defect and a safer alternate output path is used.

## Execute these steps using MCP
1. Use premiere-pro MCP tools to inspect operation-recovery state, verify the Premiere connection and active project path. If recovery is required, inspect actual current host state first, reconcile only the observed state, and acknowledge only after a bounded factual review. Do not replay uncertain operations.
2. Check offline media, and verify whether IMG_2984.MOV is online now that the exact original and linked workspace file exist. Do not alter media paths unless the current Premiere report proves it is still offline. Save the Premiere project and verify the save.
3. Audit all 17 sequence names and each sequence's video/audio track and clip counts; identify any timeline with no soundtrack or missing picture items. Do not create duplicate clips/tracks. If only S11/S12 lack music, use the installed Premiere tools to import the matching local music from C:\davinci ai\_VideoProductionStudio\02_Audio (Silent_Descent.mp3 for S11; Just_Keep_Walking.mp3 for S12), add it only if absent, trim to picture length, and verify readback. Ensure the import bin is separate/named Audio Tracks. Inspect tool schemas before mutation. Respect the existing recovery gate and expected-project-path safeguards.
4. Set an appropriate active Premiere sequence for inspection, save the project, and verify active sequence/project info.
5. Use davinci-resolve MCP to confirm the active project and save the long and short Resolve project states. Verify sequence counts, V1/A1 item counts, and that color grades remain applied. Do not re-import XML or create duplicate timelines.
6. Use davinci-resolve-advanced only for a supported read-only project inspection or an export/capability check that does not overwrite or mutate projects.
7. Use makemyclip-editor MCP to confirm 17 timelines are present in their separate workspaces and their interchange exports remain available. Do not rebuild timelines if valid.
8. Use Obscura only if there is a relevant existing style-analysis or quality-inspection tool; avoid unrelated research or installations.

## Safety / quality constraints
- All project changes must remain in the dedicated _MCP_Production tree; preserve source media and all existing user work.
- No destructive cleanup, no reinstall/upgrade of MCP plugins, no deleting or renaming existing source media.
- Do not claim a rendered MP4 exists unless its file size, codec/resolution and duration are verified.
- If a particular app bridge cannot perform an operation, report the exact blocker and continue with other MCP integrations.
- Save a structured JSON completion report to C:\davinci ai\_VideoProductionStudio\_MCP_Production\Logs\opencode_execution_report.json, including MCP servers used, operations performed, readback evidence, files written, and remaining blockers.
