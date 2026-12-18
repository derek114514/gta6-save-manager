"""GTA VI Save Manager - desktop UI (Chinese / English)."""
from __future__ import annotations

import os
import queue
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import json
import re
import webbrowser

import chapters
import core
import library

AUTO_CHECK_MS = 15_000

# ------------------------------------------------------------------ palette
BG = "#f4f4f5"
SURFACE = "#ffffff"
BORDER = "#e4e4e7"
TEXT = "#18181b"
MUTED = "#71717a"
SIDEBAR = "#18181b"
SIDEBAR_HOVER = "#232326"
SIDEBAR_SEL = "#2a2a2e"
SIDEBAR_TEXT = "#e4e4e7"
SIDEBAR_MUTED = "#8b8b93"
ACCENT = "#d6336c"
ACCENT_HOVER = "#be2a5e"
ACCENT_SOFT = "#fbe4ec"

# ------------------------------------------------------------------ strings
S = {
    "app": {"zh": "GTA VI 存档管理器", "en": "GTA VI Save Manager"},
    "runners": {"zh": "运行器", "en": "RUNNERS"},
    "add_dir": {"zh": "+  添加目录", "en": "+  Add folder"},
    "rescan": {"zh": "重新扫描磁盘", "en": "Rescan drives"},
    "scanning": {"zh": "正在扫描磁盘…", "en": "Scanning drives…"},
    "scan_done": {"zh": "扫描完成，共 {n} 个存档目录", "en": "Scan finished, {n} save folders"},
    "n_saves": {"zh": "{n} 个存档", "en": "{n} saves"},
    "n_save": {"zh": "{n} 个存档", "en": "{n} save"},
    "custom_tag": {"zh": "自定义", "en": "custom"},
    "auto_on": {"zh": "自动备份 · 每 {m} 分钟", "en": "Auto backup · every {m} min"},
    "auto_off": {"zh": "自动备份已关闭", "en": "Auto backup off"},
    "settings": {"zh": "设置", "en": "Settings"},
    "lang_btn": {"zh": "English", "en": "中文"},
    "open_folder": {"zh": "打开文件夹", "en": "Open folder"},
    "shared_with": {"zh": "同一目录还被这些运行器使用：{x}", "en": "Also used by: {x}"},
    "export": {"zh": "导出存档", "en": "Export saves"},
    "import": {"zh": "导入存档…", "en": "Import saves…"},
    "migrate": {"zh": "转到其他运行器…", "en": "Move to another runner…"},
    "migrate_note": {"zh": "VODKA、XSEmu 里的各个运行器、Darner、LarpCity、VIctory 等存档格式完全相同，直接复制过去就能读，不需要转换。"
                           "列表里也有已经装好但还没存过档的运行器；XSEmu 的运行器要先在 XSEmu 里装好才会出现。",
                     "en": "VODKA, every XSEmu runner, Darner, LarpCity, VIctory and the rest share one save format, so a "
                           "copy is all it takes. Installed runners with no saves yet are listed too; an XSEmu runner "
                           "shows up once XSEmu has installed it."},
    "no_saves_yet": {"zh": "还没有存档", "en": "no saves yet"},
    # save library
    "library": {"zh": "存档库", "en": "Save library"},
    "lib_intro": {"zh": "给存档需求更大的玩家：游戏只有 15 个手动存档位加 1 个自动存档，存档库可以保存不限数量的进度。"
                        "每条都带备注和游戏存档时间，双击就能换回游戏。库里的存档不会被游戏覆盖，换到哪个运行器都能用。",
                  "en": "For players who need more saves: the game has 15 manual slots and one autosave; the library keeps as many "
                        "as you like, each with a note and the time the game saved it. Double-click one to put it back into the game. "
                        "Library saves are never overwritten by the game and work with any runner."},
    "lib_search": {"zh": "搜索", "en": "Search"},
    "lib_add": {"zh": "存入存档库…", "en": "Add to library…"},
    "lib_add_ok": {"zh": "存入", "en": "Add"},
    "lib_replace": {"zh": "替换到游戏", "en": "Put into game"},
    "lib_note": {"zh": "备注", "en": "Note"},
    "lib_import": {"zh": "添加 zip…", "en": "Add zip…"},
    "lib_import_title": {"zh": "选择要加进存档库的存档 zip（可以多选）", "en": "Choose save zips to add to the library (several allowed)"},
    "lib_col_note": {"zh": "备注", "en": "Note"},
    "lib_col_label": {"zh": "读档名字", "en": "Load-menu name"},
    "lib_col_time": {"zh": "存档时间", "en": "Saved"},
    "lib_col_pct": {"zh": "完成度", "en": "Done"},
    "lib_col_slot": {"zh": "槽位", "en": "Slot"},
    "lib_col_src": {"zh": "来源", "en": "From"},
    "lib_no_note": {"zh": "（无备注）", "en": "(no note)"},
    "lib_auto": {"zh": "自动存档", "en": "autosave"},
    "lib_add_title": {"zh": "存入存档库", "en": "Add to the library"},
    "lib_add_body": {"zh": "选择要存进去的进度（{r}）：", "en": "Pick the saves to keep ({r}):"},
    "lib_note_prompt": {"zh": "备注（可选），比如“第三章 · 抢劫前”", "en": "Note (optional), e.g. \"chapter 3, before the heist\""},
    "lib_none": {"zh": "这个运行器里还没有剧情存档。", "en": "This runner has no story save yet."},
    "lib_added": {"zh": "已存入存档库：{n} 条", "en": "Added to the library: {n}"},
    "lib_pick": {"zh": "先在存档库里选一条。", "en": "Select a library entry first."},
    "lib_replace_q": {"zh": "把这条存档换到 {r}？\n\n备注：{note}\n读档名字：{label}\n存档时间：{time}\n完成度：{pct}%\n槽位：{slot}\n\n"
                            "会先自动备份当前存档。游戏里这个槽位现在的进度会被换掉（备份里能找回），其他存档位不动。",
                      "en": "Put this save into {r}?\n\nNote: {note}\nLoad-menu name: {label}\nSaved: {time}\nDone: {pct}%\nSlot: {slot}\n\n"
                            "Your current saves are backed up first. What is in this slot now is replaced (the backup keeps it); "
                            "the other slots are not touched."},
    "lib_replaced": {"zh": "已换到 {slot}。\n原存档已备份为 {b}。\n\n启动游戏后，在“载入游戏”里选：{label}（{time}）。\n"
                           "“继续游戏”会打开最新的那个存档；如果打开的不是它，从“载入游戏”里手动选就行。",
                     "en": "Put into {slot}.\nPrevious saves backed up as {b}.\n\nStart the game and load: {label} ({time}).\n"
                           "\"Continue\" opens the newest save; if that is not this one, pick it from Load Game."},
    "lib_replaced_auto": {"zh": "\n\n这是自动存档位，游戏下次自动保存时会覆盖它；存档库里的那一份不会变，随时可以再换回来。",
                          "en": "\n\nThis is the autosave slot: the game's next autosave overwrites it. The library copy stays, so you can put it back any time."},
    "lib_delete_q": {"zh": "从存档库里永久删除选中的 {n} 条？无法撤销。", "en": "Permanently delete {n} selected library entries? This can't be undone."},
    "lib_imported": {"zh": "从 {f} 个文件加入了 {n} 条存档。", "en": "Added {n} saves from {f} files."},
    "op_lib_add": {"zh": "存入存档库", "en": "Add to library"},
    "op_lib_replace": {"zh": "替换存档", "en": "Put save into game"},
    "op_lib_import": {"zh": "添加到存档库", "en": "Add to library"},
    # chapter select
    "chapters_btn": {"zh": "选择章节…", "en": "Chapter select…"},
    "kind_preskip": {"zh": "跳章前", "en": "Pre-skip"},
    "ch_title": {"zh": "选择章节", "en": "Chapter select"},
    "ch_need_node": {"zh": "选择章节要用到 Node.js 22 或更新版本（免费，nodejs.org），这台电脑上没找到。\n\n"
                           "也可以直接用网页版编辑器：在网页里打开存档、选章节、下载 zip，再用“导入存档…”导回来。\n\n要打开网页版编辑器吗？",
                     "en": "Chapter select needs Node.js 22 or newer (free, nodejs.org), which was not found on this PC.\n\n"
                           "You can use the web editor instead: open the save there, pick a chapter, download the zip and bring it "
                           "back with \"Import saves…\".\n\nOpen the web editor?"},
    "ch_download_q": {"zh": "第一次使用需要下载存档编辑器组件（约 3 MB）。\n\n来源：0x000NULL/gta6-save-editor（MIT 开源），"
                            "从作者网站 projects.ethanaldrich.net 下载。它里面有从游戏中提取的存档加密表，所以本工具不自带。"
                            "\n\n组件只在本机运行，你的存档不会上传。现在下载吗？",
                      "en": "The first use downloads the save editor's parts (about 3 MB).\n\nSource: 0x000NULL/gta6-save-editor (MIT), "
                            "from the author's site projects.ethanaldrich.net. They hold the save encryption tables taken from the "
                            "game, which is why this tool does not ship them.\n\nThey run on this PC only; no save is uploaded. Download now?"},
    "op_download": {"zh": "下载编辑器组件", "en": "Download editor parts"},
    "op_read_story": {"zh": "读取剧情进度", "en": "Read story progress"},
    "op_preview": {"zh": "预览", "en": "Preview"},
    "op_apply": {"zh": "应用", "en": "Apply"},
    "ch_nosave": {"zh": "这个存档目录里没有剧情存档（SARC 开头的存档位）。", "en": "No story save (SARC slot) in this save folder."},
    "ch_now": {"zh": "当前进度", "en": "Where you are"},
    "ch_n": {"zh": "第 {n} 章", "en": "Chapter {n}"},
    "ch_done_all": {"zh": "剧情已通关", "en": "Story complete"},
    "ch_sub": {"zh": "存档 {label} · {slot}{nxt}", "en": "Save {label} · {slot}{nxt}"},
    "ch_next": {"zh": " · 下一个主线：{t}", "en": " · next story mission: {t}"},
    "ch_tab_ch": {"zh": "按章节", "en": "By chapter"},
    "ch_tab_ms": {"zh": "按任务", "en": "By mission"},
    "ch_row": {"zh": "第 {n} 章开头 · {t}", "en": "Start of chapter {n} · {t}"},
    "ch_end": {"zh": "结局（通关）", "en": "End of the story"},
    "ch_fwd": {"zh": "往前跳", "en": "skip ahead"},
    "ch_back": {"zh": "往回退", "en": "go back"},
    "ch_cur": {"zh": "当前章 · 退回开头", "en": "this chapter · back to its start"},
    "ch_self": {"zh": "第一个任务 {t} 会自动开始", "en": "its first mission, {t}, starts by itself"},
    "ch_ending": {"zh": "结局分支", "en": "Ending"},
    "ch_end_a": {"zh": "A：击毙 Méndez（默认）", "en": "A: shoot Méndez (default)"},
    "ch_end_b": {"zh": "B：接受 Méndez 的交易", "en": "B: take Méndez's deal"},
    "ms_col_title": {"zh": "任务", "en": "Mission"},
    "ms_col_ch": {"zh": "章", "en": "Ch."},
    "ms_col_state": {"zh": "状态", "en": "State"},
    "ms_col_do": {"zh": "选中后", "en": "If chosen"},
    "ms_side": {"zh": "显示支线任务", "en": "Show side jobs"},
    "ms_all": {"zh": "全部章节", "en": "All chapters"},
    "st_done": {"zh": "已完成", "en": "done"},
    "st_on offer": {"zh": "可接", "en": "on offer"},
    "st_not yet": {"zh": "未到", "en": "not yet"},
    "st_cut off": {"zh": "已错过", "en": "missed"},
    "do_back": {"zh": "退回到这里", "en": "go back to it"},
    "do_complete": {"zh": "直接完成", "en": "complete it"},
    "do_skip": {"zh": "跳到这里", "en": "skip to it"},
    "do_none": {"zh": "不可用", "en": "not possible"},
    "pv_pick": {"zh": "先在上面选一个目标，再点“预览”。", "en": "Pick a target above, then Preview."},
    "pv_how_skip": {"zh": "往前跳", "en": "Skip ahead"},
    "pv_how_rewind": {"zh": "往回退", "en": "Go back"},
    "pv_how_complete": {"zh": "直接完成任务", "en": "Complete the mission"},
    "pv_nothing": {"zh": "不需要改动：存档已经在这里了。", "en": "Nothing to change: the save is already there."},
    "pv_passes": {"zh": "将经过 {n} 个任务：{x}", "en": "{n} missions will be passed: {x}"},
    "pv_after": {"zh": "之后：{w}", "en": "Afterwards: {w}"},
    "pv_unnamed": {"zh": "，另有 {n} 个无名剧情步骤", "en": ", and {n} unnamed story steps"},
    "pv_offer": {"zh": "可接任务：{x}", "en": "On offer: {x}"},
    "pv_pct": {"zh": "剧情进度 {s}% · 读档显示 {label}", "en": "Story {s}% · load menu shows {label}"},
    "pv_notes": {"zh": "注意", "en": "Keep in mind"},
    "pv_rewards": {"zh": "被跳过的任务不会发放奖励：物品、车辆、解锁、联系人都没有{cash}。",
                   "en": "Skipped missions hand out nothing: no items, vehicles, unlocks or contacts{cash}."},
    "pv_cash": {"zh": "，剧情奖金 ${c} 也不会加", "en": ", and the story's award cash (${c}) is not added"},
    "pv_rewind": {"zh": "往回退还没有在游戏里实测过（编辑器作者的说明）。更早任务给过的东西会保留。",
                  "en": "Going back has not been load-tested in the game yet (the editor author's note). What later missions handed out stays."},
    "pv_tested": {"zh": "编辑器作者在 VIctory / larp 上实测过：第 2～5 章开头和结局都能正常读档。VODKA 是 larp 分支，格式相同。",
                  "en": "Load-tested by the editor's author on VIctory / larp: chapter 2–5 starts and the end. VODKA is a larp fork with the same format."},
    "pv_self": {"zh": "{t} 会自动开始：读档后会直接进入这个任务（带过场动画）。", "en": "{t} starts by itself: the save loads straight into it, cutscene first."},
    "pv_self_past": {"zh": "越过 {t}（把它也算作完成）", "en": "Skip past {t} too (count it as done)"},
    "pv_backup": {"zh": "应用前会自动备份当前存档，写入后可以在备份列表里随时恢复。", "en": "Your current saves are backed up first and can be restored from the backup list."},
    "pv_close": {"zh": "请先关闭游戏再应用。", "en": "Close the game before applying."},
    "ch_apply_q": {"zh": "确定把存档改为：{what}？\n\n会先备份当前存档。", "en": "Change the save to: {what}?\n\nYour current saves are backed up first."},
    "ch_applied": {"zh": "已写入 {v}。\n原存档已备份为 {b}。\n\n启动游戏，在“载入游戏”里选最上面的存档：{label}", "en": "Written as {v}.\nPrevious saves backed up as {b}.\n\nStart the game and load the top save: {label}"},
    "ch_failed_engine": {"zh": "编辑器无法处理这个目标：{e}", "en": "The editor cannot do this: {e}"},
    "ch_source": {"zh": "章节功能基于 0x000NULL/gta6-save-editor（MIT）。组件版本：{v}", "en": "Built on 0x000NULL/gta6-save-editor (MIT). Parts: {v}"},
    "ch_update": {"zh": "更新组件", "en": "Update parts"},
    "no_targets": {"zh": "没有找到其他运行器，可以用下面的“其他文件夹…”手动选。", "en": "No other runner found. Use \"Other folder…\" below."},
    "other_folder": {"zh": "其他文件夹…", "en": "Other folder…"},
    "pick_target": {"zh": "选择目标运行器的文件夹（程序所在文件夹或它的 data 文件夹）",
                    "en": "Choose the target runner's folder (its program folder or its data folder)"},
    "slots": {"zh": "当前存档", "en": "Current saves"},
    "backups": {"zh": "备份", "en": "Backups"},
    "col_slot": {"zh": "槽位", "en": "Slot"},
    "col_modified": {"zh": "修改时间", "en": "Modified"},
    "col_size": {"zh": "大小", "en": "Size"},
    "col_name": {"zh": "名称", "en": "Name"},
    "col_time": {"zh": "时间", "en": "Date"},
    "col_kind": {"zh": "类型", "en": "Type"},
    "col_count": {"zh": "槽位", "en": "Slots"},
    "kind_manual": {"zh": "手动", "en": "Manual"},
    "kind_auto": {"zh": "自动", "en": "Auto"},
    "kind_preimport": {"zh": "导入前", "en": "Pre-import"},
    "kind_external": {"zh": "外部", "en": "External"},
    "restore": {"zh": "恢复", "en": "Restore"},
    "rename": {"zh": "重命名", "en": "Rename"},
    "delete": {"zh": "删除", "en": "Delete"},
    "log": {"zh": "日志", "en": "Log"},
    "ready": {"zh": "就绪", "en": "Ready"},
    "empty_title": {"zh": "没有找到 GTA VI 存档目录", "en": "No GTA VI save folder found"},
    "empty_body": {"zh": "开着游戏时会自动识别，也会扫描各个磁盘。还是找不到的话，手动选择模拟器的 data 文件夹（里面有 7952987A）。",
                   "en": "Saves are found automatically while the game is running and by scanning your drives. "
                         "If nothing shows up, pick the emulator's data folder (it contains 7952987A)."},
    "empty_btn": {"zh": "选择文件夹…", "en": "Choose folder…"},
    "detected": {"zh": "找到 {n} 个存档目录", "en": "Found {n} save folders"},
    "note_title": {"zh": "导出存档", "en": "Export saves"},
    "note_prompt": {"zh": "备注（可选），比如“第三章开始前”", "en": "Note (optional), e.g. \"before chapter 3\""},
    "ok": {"zh": "确定", "en": "OK"},
    "cancel": {"zh": "取消", "en": "Cancel"},
    "exported": {"zh": "已导出：{p}", "en": "Exported: {p}"},
    "exported_q": {"zh": "已保存到：\n{p}\n\n打开所在文件夹？", "en": "Saved to:\n{p}\n\nOpen the folder?"},
    "done": {"zh": "完成", "en": "Done"},
    "busy": {"zh": "上一个操作还没完成。", "en": "Another operation is still running."},
    "failed": {"zh": "{a}失败", "en": "{a} failed"},
    "op_export": {"zh": "导出", "en": "Export"},
    "op_import": {"zh": "导入", "en": "Import"},
    "pick_zip": {"zh": "选择存档压缩包", "en": "Choose a save archive"},
    "zip_types": {"zh": "存档压缩包", "en": "Save archive"},
    "all_files": {"zh": "所有文件", "en": "All files"},
    "use_folder_q": {"zh": "没有选择文件。改为选择一个存档文件夹？", "en": "No file chosen. Pick a save folder instead?"},
    "pick_folder": {"zh": "选择包含 saves 或 SARC 槽位的文件夹", "en": "Choose a folder containing saves or SARC slots"},
    "close_game": {"zh": "请先关闭游戏", "en": "Close the game first"},
    "close_game_body": {"zh": "正在运行：{p}\n\n完全退出游戏或模拟器后再导入。", "en": "Running: {p}\n\nQuit the game / emulator completely, then import."},
    "confirm_import": {"zh": "确认导入", "en": "Confirm import"},
    "ci_source": {"zh": "来源：{x}", "en": "From: {x}"},
    "ci_from": {"zh": "导出自：{x}", "en": "Exported from: {x}"},
    "ci_slots": {"zh": "包含 {n} 个槽位：", "en": "{n} slots:"},
    "ci_more": {"zh": "   …共 {n} 个", "en": "   …{n} in total"},
    "ci_target": {"zh": "目标：{x}", "en": "Into: {x}"},
    "ci_replace": {"zh": "方式：替换目标的全部存档", "en": "Mode: replace all saves in the target"},
    "ci_merge": {"zh": "方式：合并（同名存档位整个替换）", "en": "Mode: merge (replace matching slots)"},
    "ci_backup": {"zh": "导入前会自动备份目标当前的存档。", "en": "The target's current saves are backed up first."},
    "ci_go": {"zh": "继续？", "en": "Continue?"},
    "imported": {"zh": "已导入 {n} 个槽位到 {r}", "en": "Imported {n} slots into {r}"},
    "imported_pre": {"zh": "原存档已备份为 {p}", "en": "Previous saves backed up as {p}"},
    "imported_tip": {"zh": "启动游戏后在“载入游戏”里选择存档。", "en": "Start the game and pick the save from Load Game."},
    "select_backup": {"zh": "先在列表里选一个备份。", "en": "Select a backup first."},
    "need_two": {"zh": "至少要有两个不同的存档目录才能复制。可以先“添加目录”。",
                 "en": "You need at least two different save folders. Use \"Add folder\" first."},
    "migrate_title": {"zh": "转到其他运行器", "en": "Move to another runner"},
    "migrate_body": {"zh": "把 {r} 的存档复制到：", "en": "Copy the saves of {r} to:"},
    "migrate_go": {"zh": "开始转换", "en": "Copy saves"},
    "rename_title": {"zh": "重命名备份", "en": "Rename backup"},
    "rename_prompt": {"zh": "新名称", "en": "New name"},
    "delete_q": {"zh": "永久删除选中的 {n} 个备份？无法撤销。", "en": "Permanently delete {n} selected backup(s)? This can't be undone."},
    "pick_data": {"zh": "选择模拟器的 data 文件夹（里面有 7952987A）", "en": "Choose the emulator's data folder (contains 7952987A)"},
    "not_data": {"zh": "这个文件夹里没有 7952987A。请选择模拟器的 data 文件夹，或 7952987A / saves 文件夹本身。",
                 "en": "No 7952987A folder here. Pick the emulator's data folder, or the 7952987A / saves folder itself."},
    "not_data_t": {"zh": "不是存档目录", "en": "Not a save folder"},
    "remove_custom": {"zh": "从列表移除", "en": "Remove from list"},
    "s_lang": {"zh": "语言", "en": "Language"},
    "s_backup_dir": {"zh": "备份位置", "en": "Backup location"},
    "s_change": {"zh": "更改…", "en": "Change…"},
    "s_auto": {"zh": "存档有变化时自动备份", "en": "Back up automatically when saves change"},
    "s_interval": {"zh": "最短间隔（分钟）", "en": "Minimum interval (minutes)"},
    "s_keep": {"zh": "最多保留自动备份", "en": "Keep at most (auto backups)"},
    "s_storage": {"zh": "备份和导入时包含游戏设置（storage）", "en": "Include game settings (storage) in backups and imports"},
    "s_mode": {"zh": "导入方式", "en": "Import mode"},
    "s_replace": {"zh": "替换全部存档（推荐）", "en": "Replace all saves (recommended)"},
    "s_merge": {"zh": "合并：同名存档位整个替换，其他存档位保留", "en": "Merge: replace matching slots, keep the rest"},
    "s_save": {"zh": "保存", "en": "Save"},
    "auto_done": {"zh": "自动备份 {r} → {p}", "en": "Auto backup {r} → {p}"},
    "auto_fail": {"zh": "自动备份失败：{e}", "en": "Auto backup failed: {e}"},
}


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def elide(s: str, n: int) -> str:
    s = core.display_path(s)
    return s if len(s) <= n else s[: n // 2 - 1] + " … " + s[-(n // 2 - 2):]


def _blend(c1: str, c2: str, a: float) -> str:
    x = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(p + (q - p) * a) for p, q in zip(x, y))


def make_indicator(root, size: int, kind: str, on: bool) -> tk.PhotoImage:
    """Draw a checkbox / radio indicator with simple anti-aliasing (supersampled)."""
    gap = max(6, size // 2)
    img = tk.PhotoImage(master=root, width=size + gap, height=size)
    ss = 4
    r = size / 2
    for y in range(size):
        row = []
        for x in range(size):
            cover_fill = cover_in = 0
            for sy in range(ss):
                for sx in range(ss):
                    px, py = x + (sx + 0.5) / ss, y + (sy + 0.5) / ss
                    if kind == "radio":
                        dist = ((px - r) ** 2 + (py - r) ** 2) ** 0.5
                        inside, inner = dist <= r - 0.3, dist <= r - 1.6
                    else:
                        m = 0.3
                        inside = m <= px <= size - m and m <= py <= size - m
                        inner = 1.6 <= px <= size - 1.6 and 1.6 <= py <= size - 1.6
                    cover_fill += inside
                    cover_in += inner
            a_out, a_in = cover_fill / ss ** 2, cover_in / ss ** 2
            if on:
                col = _blend(SURFACE, ACCENT, a_out)
            else:
                col = _blend(_blend(SURFACE, "#a1a1aa", a_out), SURFACE, a_in)
            row.append(col)
        img.put("{" + " ".join(row) + "}", to=(0, y))
    if on:
        if kind == "radio":
            c, rr = size / 2, size * 0.2
            for y in range(size):
                for x in range(size):
                    cov = sum(((x + (sx + .5) / ss - c) ** 2 + (y + (sy + .5) / ss - c) ** 2) <= rr * rr
                              for sx in range(ss) for sy in range(ss)) / ss ** 2
                    if cov:
                        img.put(_blend(ACCENT, "#ffffff", cov), (x, y))
        else:
            pts = [(0.24, 0.52), (0.42, 0.70), (0.76, 0.32)]
            th = max(1.0, size * 0.09)
            for y in range(size):
                for x in range(size):
                    cov = 0
                    for sx in range(ss):
                        for sy in range(ss):
                            px, py = (x + (sx + .5) / ss) / size, (y + (sy + .5) / ss) / size
                            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                                dx, dy = bx - ax, by - ay
                                t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
                                if ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5 * size <= th:
                                    cov += 1
                                    break
                    if cov:
                        img.put(_blend(ACCENT, "#ffffff", cov / ss ** 2), (x, y))
    return img


def fmt_time(t: float) -> str:
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")


def system_lang() -> str:
    try:
        import ctypes
        return "zh" if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x04 else "en"
    except Exception:
        return "en"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = core.load_config()
        defaults = dict(custom_dirs=[], found_dirs=[], backup_root=str(core.default_backup_root()), auto_enabled=True,
                        auto_minutes=10, auto_keep=30, include_storage=False, import_mode="replace",
                        lang=system_lang())
        for k, v in defaults.items():
            self.cfg.setdefault(k, v)
        core.LANG = self.cfg["lang"]

        self.runners: list[core.Runner] = []
        self.sel_key: str | None = None
        self.busy = False
        self.msgq: queue.Queue = queue.Queue()
        self.logs: list[str] = []
        self.auto_state: dict[str, dict] = {}

        self.configure(bg=BG)
        self._style()
        self._build()
        self.refresh_runners()

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(int(sw * 0.62), sw - 60), min(int(sh * 0.7), sh - 80)
        w, h = max(w, self.winfo_reqwidth()), max(h, self.winfo_reqheight())
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 3}")
        self.minsize(self.winfo_reqwidth(), min(h, self.winfo_reqheight() + 120))

        self.after(200, self._poll_queue)
        self.after(AUTO_CHECK_MS, self._auto_tick)
        self.after(400, self.start_scan)

    # ------------------------------------------------------------------ helpers
    def t(self, key: str, **kw) -> str:
        return S[key][core.LANG].format(**kw)

    @property
    def font(self) -> str:
        return "Microsoft YaHei UI" if core.LANG == "zh" else "Segoe UI"

    def f(self, size=10, weight="normal"):
        return (self.font, size, weight)

    def _style(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        base = self.f(10)
        st.configure(".", font=base, background=BG, foreground=TEXT, bordercolor=BORDER,
                     lightcolor=BG, darkcolor=BG, troughcolor=BG, focuscolor=BG)
        for name, bg, fg, hov, border in (
            ("Accent.TButton", ACCENT, "#ffffff", ACCENT_HOVER, ACCENT),
            ("Plain.TButton", SURFACE, TEXT, "#f0f0f1", BORDER),
        ):
            st.configure(name, background=bg, foreground=fg, bordercolor=border, lightcolor=bg,
                         darkcolor=bg, padding=(16, 7), font=self.f(10, "bold" if "Accent" in name else "normal"),
                         focusthickness=0, relief="flat")
            off_bg, off_fg = ("#eeb8ca", "#ffffff") if "Accent" in name else (SURFACE, "#a1a1aa")
            st.map(name, background=[("disabled", off_bg), ("pressed", hov), ("active", hov)],
                   foreground=[("disabled", off_fg)], bordercolor=[("disabled", off_bg if "Accent" in name else BORDER)],
                   lightcolor=[("disabled", off_bg), ("active", hov)], darkcolor=[("disabled", off_bg), ("active", hov)])
        st.configure("Small.TButton", background=BG, foreground=TEXT, bordercolor=BG, lightcolor=BG,
                     darkcolor=BG, padding=(10, 3), font=self.f(9), relief="flat", width=-1)
        st.map("Small.TButton", background=[("active", "#e4e4e7")], bordercolor=[("active", "#e4e4e7")],
               lightcolor=[("active", "#e4e4e7")], darkcolor=[("active", "#e4e4e7")])

        st.layout("Clean.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure("Clean.Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                     rowheight=int(self.winfo_fpixels("1c") * 0.85), borderwidth=0, font=base)
        st.map("Clean.Treeview", background=[("selected", ACCENT_SOFT)], foreground=[("selected", TEXT)])
        st.configure("Clean.Treeview.Heading", background=SURFACE, foreground=MUTED, relief="flat",
                     font=self.f(9), padding=(6, 6), bordercolor=SURFACE, lightcolor=SURFACE, darkcolor=SURFACE)
        st.map("Clean.Treeview.Heading", background=[("active", SURFACE)])
        st.configure("Vertical.TScrollbar", background=BG, troughcolor=SURFACE, bordercolor=SURFACE,
                     arrowcolor=MUTED, lightcolor=BG, darkcolor=BG, gripcount=0)
        if not hasattr(self, "_ind"):
            size = max(14, round(self.winfo_fpixels("0.38c")))
            self._ind = {f"{k}{int(on)}": make_indicator(self, size, k, on)
                         for k in ("check", "radio") for on in (False, True)}
            st.element_create("Nice.Checkbutton.indicator", "image", self._ind["check0"],
                              ("selected", self._ind["check1"]), sticky="w")
            st.element_create("Nice.Radiobutton.indicator", "image", self._ind["radio0"],
                              ("selected", self._ind["radio1"]), sticky="w")
        for w in ("Checkbutton", "Radiobutton"):
            st.layout(f"T{w}", [(f"{w}.padding", {"sticky": "nswe", "children": [
                (f"Nice.{w}.indicator", {"side": "left", "sticky": ""}),
                (f"{w}.label", {"side": "left", "sticky": "nswe"})]})])
            st.configure(f"T{w}", background=SURFACE, font=base, padding=(0, 2))
            st.map(f"T{w}", background=[("active", SURFACE)])
        st.configure("TSpinbox", fieldbackground=SURFACE, arrowsize=12, padding=4)
        st.configure("TEntry", fieldbackground=SURFACE, padding=6)

    # ------------------------------------------------------------------ layout
    def _build(self):
        self.title(self.t("app"))
        for w in self.winfo_children():
            w.destroy()

        # sidebar
        self.side = tk.Frame(self, bg=SIDEBAR, width=260)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        tk.Label(self.side, text=self.t("app"), bg=SIDEBAR, fg="#ffffff", font=self.f(12, "bold"),
                 anchor="w").pack(fill="x", padx=20, pady=(22, 2))
        tk.Label(self.side, text="Title 7952987A", bg=SIDEBAR, fg=SIDEBAR_MUTED, font=self.f(8),
                 anchor="w").pack(fill="x", padx=20)
        tk.Label(self.side, text=self.t("runners").upper() if core.LANG == "en" else self.t("runners"),
                 bg=SIDEBAR, fg=SIDEBAR_MUTED, font=self.f(8, "bold"), anchor="w").pack(fill="x", padx=20, pady=(26, 6))
        self.runner_list = tk.Frame(self.side, bg=SIDEBAR)
        self.runner_list.pack(fill="x")
        add = tk.Label(self.side, text=self.t("add_dir"), bg=SIDEBAR, fg=SIDEBAR_MUTED, font=self.f(9),
                       anchor="w", cursor="hand2")
        add.pack(fill="x", padx=20, pady=(8, 0))
        add.bind("<Button-1>", lambda e: self.add_custom_dir())
        self._hover_fg(add, SIDEBAR_MUTED, "#ffffff")
        self.scan_lbl = tk.Label(self.side, text=self.t("rescan"), bg=SIDEBAR, fg=SIDEBAR_MUTED, font=self.f(9),
                                 anchor="w", cursor="hand2")
        self.scan_lbl.pack(fill="x", padx=20, pady=(6, 0))
        self.scan_lbl.bind("<Button-1>", lambda e: self.start_scan())
        self._hover_fg(self.scan_lbl, SIDEBAR_MUTED, "#ffffff")

        bottom = tk.Frame(self.side, bg=SIDEBAR)
        bottom.pack(side="bottom", fill="x", padx=20, pady=18)
        self.auto_lbl = tk.Label(bottom, bg=SIDEBAR, fg=SIDEBAR_MUTED, font=self.f(9), anchor="w")
        self.auto_lbl.pack(fill="x")
        links = tk.Frame(bottom, bg=SIDEBAR)
        links.pack(fill="x", pady=(10, 0))
        for txt, cmd in ((self.t("settings"), self.open_settings), (self.t("lang_btn"), self.toggle_lang),
                         (self.t("log"), self.open_log)):
            l = tk.Label(links, text=txt, bg=SIDEBAR, fg=SIDEBAR_TEXT, font=self.f(9), cursor="hand2")
            l.pack(side="left", padx=(0, 16))
            l.bind("<Button-1>", lambda e, c=cmd: c())
            self._hover_fg(l, SIDEBAR_TEXT, ACCENT)

        # main
        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

        status = tk.Frame(self.main, bg=BG)
        status.pack(side="bottom", fill="x", padx=28, pady=(0, 12))
        self.status_lbl = tk.Label(status, text=self.t("ready"), bg=BG, fg=MUTED, font=self.f(9), anchor="w")
        self.status_lbl.pack(side="left", fill="x", expand=True)

        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=28, pady=(22, 8))
        self._update_auto_label()

    def _hover_fg(self, w, normal, hover):
        w.bind("<Enter>", lambda e: w.configure(fg=hover))
        w.bind("<Leave>", lambda e: w.configure(fg=normal))

    def _card(self, parent) -> tk.Frame:
        return tk.Frame(parent, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)

    def _build_content(self):
        for w in self.content.winfo_children():
            w.destroy()
        r = self.current()
        if not r:
            box = tk.Frame(self.content, bg=BG)
            box.place(relx=0.5, rely=0.42, anchor="center")
            tk.Label(box, text=self.t("empty_title"), bg=BG, fg=TEXT, font=self.f(14, "bold")).pack()
            tk.Label(box, text=self.t("empty_body"), bg=BG, fg=MUTED, font=self.f(10), wraplength=420,
                     justify="center").pack(pady=(8, 16))
            ttk.Button(box, text=self.t("empty_btn"), style="Accent.TButton", command=self.add_custom_dir).pack()
            return

        head = tk.Frame(self.content, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text=r.short_name, bg=BG, fg=TEXT, font=self.f(17, "bold"), anchor="w").pack(fill="x")
        sub = tk.Frame(head, bg=BG)
        sub.pack(fill="x", pady=(4, 0))
        tk.Label(sub, text=elide(str(r.saves_dir), 90), bg=BG, fg=MUTED, font=self.f(9), anchor="w").pack(side="left")
        link = tk.Label(sub, text=self.t("open_folder"), bg=BG, fg=ACCENT, font=self.f(9), cursor="hand2")
        link.pack(side="left", padx=(12, 0))
        link.bind("<Button-1>", lambda e: self.open_saves_dir())
        if r.custom:
            rm = tk.Label(sub, text=self.t("remove_custom"), bg=BG, fg=MUTED, font=self.f(9), cursor="hand2")
            rm.pack(side="left", padx=(12, 0))
            rm.bind("<Button-1>", lambda e: self.remove_custom_dir())
            self._hover_fg(rm, MUTED, TEXT)
        if r.alias_names:
            tk.Label(head, text=self.t("shared_with", x=", ".join(r.alias_names)), bg=BG, fg=MUTED,
                     font=self.f(9), anchor="w").pack(fill="x", pady=(2, 0))

        acts = tk.Frame(self.content, bg=BG)
        acts.pack(fill="x", pady=(18, 18))
        ttk.Button(acts, text=self.t("export"), style="Accent.TButton", command=self.do_export).pack(side="left")
        ttk.Button(acts, text=self.t("import"), style="Plain.TButton", command=self.do_import_file).pack(side="left", padx=8)
        ttk.Button(acts, text=self.t("migrate"), style="Plain.TButton", command=self.do_migrate).pack(side="left")
        ttk.Button(acts, text=self.t("chapters_btn"), style="Plain.TButton", command=self.do_chapters).pack(side="left", padx=8)

        # current saves
        self.slot_hdr = self._section_header(self.content, self.t("slots"))
        card = self._card(self.content)
        card.pack(fill="x")
        self.slot_tree = ttk.Treeview(card, style="Clean.Treeview", columns=("time", "size"), height=4,
                                      show="tree headings", selectmode="none")
        self.slot_tree.heading("#0", text=self.t("col_slot"), anchor="w")
        self.slot_tree.column("#0", width=280, anchor="w")
        self.slot_tree.heading("time", text=self.t("col_modified"), anchor="w")
        self.slot_tree.column("time", width=160, anchor="w")
        self.slot_tree.heading("size", text=self.t("col_size"), anchor="e")
        self.slot_tree.column("size", width=90, anchor="e")
        self.slot_tree.pack(fill="x", padx=8, pady=(2, 6))

        # backups | save library: two tabs over one card
        head = tk.Frame(self.content, bg=BG)
        head.pack(fill="x", pady=(22, 8))
        self.tab_labels = {}
        for key, title in (("backups", self.t("backups")), ("library", self.t("library"))):
            f = tk.Frame(head, bg=BG, cursor="hand2")
            f.pack(side="left", padx=(0, 24))
            lab = tk.Label(f, text=title, bg=BG, font=self.f(11, "bold"), cursor="hand2")
            lab.pack(side="left")
            cnt = tk.Label(f, text="", bg=BG, fg=MUTED, font=self.f(10), cursor="hand2")
            cnt.pack(side="left", padx=(8, 0))
            for w in (f, lab, cnt):
                w.bind("<Button-1>", lambda e, k=key: self.switch_lower(k))
            self.tab_labels[key] = (lab, cnt)
        self.lower_btns = tk.Frame(head, bg=BG)
        self.lower_btns.pack(side="right")
        card = self._card(self.content)
        card.pack(fill="both", expand=True)
        self.bk_frame = tk.Frame(card, bg=SURFACE)
        self.lib_frame = tk.Frame(card, bg=SURFACE)
        self._build_library(self.lib_frame)
        inner = tk.Frame(self.bk_frame, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=8, pady=(2, 6))
        self.bk_tree = ttk.Treeview(inner, style="Clean.Treeview", columns=("time", "kind", "count", "size"),
                                    show="tree headings")
        self.bk_tree.heading("#0", text=self.t("col_name"), anchor="w")
        self.bk_tree.column("#0", width=300, anchor="w")
        for col, key, w, anc in (("time", "col_time", 140, "w"), ("kind", "col_kind", 90, "w"),
                                 ("count", "col_count", 60, "e"), ("size", "col_size", 80, "e")):
            self.bk_tree.heading(col, text=self.t(key), anchor=anc)
            self.bk_tree.column(col, width=w, anchor=anc, stretch=(col == "time"))
        sb = ttk.Scrollbar(inner, orient="vertical", command=self.bk_tree.yview)
        self.bk_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.bk_tree.pack(fill="both", expand=True)
        self.bk_tree.bind("<Double-1>", lambda e: self.do_restore_selected())
        self.bk_tree.tag_configure("muted", foreground=MUTED)
        self.switch_lower(self.cfg.get("lower_tab", "backups"), save=False)

    def _build_library(self, parent):
        intro = self.t("lib_intro")
        if core.LANG == "zh":  # Tk wraps at spaces first: keep "15 个" together and let Chinese wrap anywhere
            intro = intro.replace(" ", " ")
        lab = tk.Label(parent, text=intro, bg=SURFACE, fg=MUTED, font=self.f(9), justify="left", anchor="w")
        lab.pack(fill="x", padx=14, pady=(10, 6))
        lab.bind("<Configure>", lambda e: lab.configure(wraplength=max(200, e.width - 4)))
        row = tk.Frame(parent, bg=SURFACE)
        row.pack(fill="x", padx=14, pady=(0, 4))
        tk.Label(row, text=self.t("lib_search"), bg=SURFACE, fg=MUTED, font=self.f(9)).pack(side="left")
        self.lib_q = tk.StringVar()
        ttk.Entry(row, textvariable=self.lib_q, width=30, font=self.f(9)).pack(side="left", padx=(6, 0))
        self.lib_q.trace_add("write", lambda *a: self.refresh_library())
        inner = tk.Frame(parent, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=8, pady=(2, 6))
        self.lib_tree = ttk.Treeview(inner, style="Clean.Treeview", columns=("label", "time", "pct", "slot", "src"),
                                     show="tree headings")
        self.lib_tree.heading("#0", text=self.t("lib_col_note"), anchor="w")
        px = lambda cm: int(self.winfo_fpixels(f"{cm}c"))
        self.lib_tree.column("#0", width=px(5.5), minwidth=px(3), anchor="w")
        for col, key, w, anc in (("label", "lib_col_label", 4.8, "w"), ("time", "lib_col_time", 3.6, "w"),
                                 ("pct", "lib_col_pct", 1.7, "e"), ("slot", "lib_col_slot", 2.4, "w"), ("src", "lib_col_src", 2.6, "w")):
            self.lib_tree.heading(col, text=self.t(key), anchor=anc)
            self.lib_tree.column(col, width=px(w), minwidth=px(w * 0.8), anchor=anc, stretch=col in ("label",))
        sb = ttk.Scrollbar(inner, orient="vertical", command=self.lib_tree.yview)
        self.lib_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.lib_tree.pack(fill="both", expand=True)
        self.lib_tree.bind("<Double-1>", lambda e: self.do_lib_replace())
        self.lib_tree.tag_configure("muted", foreground=MUTED)

    def switch_lower(self, key: str, save: bool = True):
        if key not in ("backups", "library"):
            key = "backups"
        self.lower_tab = key
        for k, (lab, cnt) in self.tab_labels.items():
            lab.configure(fg=TEXT if k == key else MUTED)
        for w in self.lower_btns.winfo_children():
            w.destroy()
        if key == "backups":
            btns = ((self.t("restore"), self.do_restore_selected), (self.t("rename"), self.rename_backup),
                    (self.t("delete"), self.delete_backup), (self.t("open_folder"), self.open_backup_dir))
        else:
            btns = ((self.t("lib_add"), self.do_lib_add), (self.t("lib_replace"), self.do_lib_replace),
                    (self.t("lib_note"), self.do_lib_note), (self.t("delete"), self.do_lib_delete),
                    (self.t("lib_import"), self.do_lib_import), (self.t("open_folder"), self.open_lib_dir))
        for i, (txt, cmd) in enumerate(btns):
            style = "Small.TButton"
            ttk.Button(self.lower_btns, text=txt, style=style, command=cmd).pack(side="left", padx=(4, 0))
        self.bk_frame.pack_forget()
        self.lib_frame.pack_forget()
        (self.bk_frame if key == "backups" else self.lib_frame).pack(fill="both", expand=True)
        if save and self.cfg.get("lower_tab") != key:
            self.cfg["lower_tab"] = key
            core.save_config(self.cfg)

    def _section_header(self, parent, title, pady=(0, 8)):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=pady)
        row.title = tk.Label(row, text=title, bg=BG, fg=TEXT, font=self.f(11, "bold"))
        row.title.pack(side="left")
        row.count = tk.Label(row, text="", bg=BG, fg=MUTED, font=self.f(10))
        row.count.pack(side="left", padx=(8, 0))
        row.btns = tk.Frame(row, bg=BG)
        row.btns.pack(side="right")
        return row

    def _render_sidebar(self):
        for w in self.runner_list.winfo_children():
            w.destroy()
        for r in self.runners:
            sel = r.key == self.sel_key
            bg = SIDEBAR_SEL if sel else SIDEBAR
            item = tk.Frame(self.runner_list, bg=bg, cursor="hand2")
            item.pack(fill="x")
            bar = tk.Frame(item, bg=ACCENT if sel else bg, width=3)
            bar.pack(side="left", fill="y")
            body = tk.Frame(item, bg=bg)
            body.pack(side="left", fill="x", expand=True, padx=(17, 12), pady=8)
            portable = r.key.startswith("portable-")
            title = r.short_name.split(" (")[0] if portable else r.short_name
            name = tk.Label(body, text=elide(title, 24), bg=bg, fg="#ffffff" if sel else SIDEBAR_TEXT,
                            font=self.f(10, "bold" if sel else "normal"), anchor="w")
            name.pack(fill="x")
            n = len(core.list_slots(r.saves_dir))
            extra = f"  ·  {self.t('custom_tag')}" if r.custom else ""
            if portable:
                extra = f"  ·  {elide(str(r.data_dir.parent), 22)}"
            subl = tk.Label(body, text=self.t("n_save" if n == 1 else "n_saves", n=n) + extra, bg=bg, fg=SIDEBAR_MUTED, font=self.f(8), anchor="w")
            subl.pack(fill="x")
            widgets = (item, body, name, subl)
            for w in widgets:
                w.bind("<Button-1>", lambda e, k=r.key: self.select_runner(k))
                if not sel:
                    w.bind("<Enter>", lambda e, ws=widgets, b=bar: [x.configure(bg=SIDEBAR_HOVER) for x in ws + (b,)])
                    w.bind("<Leave>", lambda e, ws=widgets, b=bar: [x.configure(bg=SIDEBAR) for x in ws + (b,)])

    def _update_auto_label(self):
        if hasattr(self, "auto_lbl"):
            self.auto_lbl.configure(text=self.t("auto_on", m=self.cfg["auto_minutes"]) if self.cfg["auto_enabled"]
                                    else self.t("auto_off"))

    # ------------------------------------------------------------------ state
    def current(self) -> core.Runner | None:
        for r in self.runners:
            if r.key == self.sel_key:
                return r
        return None

    def select_runner(self, key):
        self.sel_key = key
        self._render_sidebar()
        self._build_content()
        self.refresh_tables()

    def log(self, text: str):
        line = f"{datetime.now():%H:%M:%S}  {text}"
        self.logs.append(line)
        if hasattr(self, "status_lbl"):
            self.status_lbl.configure(text=text)
        if getattr(self, "log_txt", None) and self.log_txt.winfo_exists():
            self.log_txt.configure(state="normal")
            self.log_txt.insert("end", line + "\n")
            self.log_txt.see("end")
            self.log_txt.configure(state="disabled")

    @property
    def backup_root(self) -> Path:
        return Path(self.cfg["backup_root"])

    def bk_dir(self, r: core.Runner) -> Path:
        return core.runner_backup_dir(self.backup_root, r)

    def start_scan(self):
        if getattr(self, "_scanning", False):
            return
        self._scanning = True
        if self.scan_lbl.winfo_exists():
            self.scan_lbl.configure(text=self.t("scanning"))

        def work():
            try:
                dirs = core.scan_disks()
            except Exception:  # noqa: BLE001
                dirs = []
            self.msgq.put(("scan", None, dirs))

        threading.Thread(target=work, daemon=True).start()

    def _remember(self, dirs) -> bool:
        known = {core._norm(Path(d)) for d in self.cfg["found_dirs"]}
        new = [str(d) for d in dirs if core._norm(Path(d)) not in known]
        if new:
            self.cfg["found_dirs"] += new
            core.save_config(self.cfg)
        return bool(new)

    def refresh_runners(self):
        # forget remembered folders that no longer exist
        alive = [d for d in self.cfg["found_dirs"] if (Path(d) / core.TITLE_ID).is_dir()]
        if alive != self.cfg["found_dirs"]:
            self.cfg["found_dirs"] = alive
            core.save_config(self.cfg)
        self.runners = core.detect_runners(self.cfg["custom_dirs"], self.cfg["found_dirs"])
        self._remember([r.data_dir for r in self.runners if r.key.startswith("portable-")])
        if not self.current():
            # pick the folder with the most recently written save (usually the one you're playing)
            def latest(r):
                slots = core.list_slots(r.saves_dir)
                return slots[0].mtime if slots else 0
            self.sel_key = max(self.runners, key=latest).key if self.runners else None
        self._render_sidebar()
        self._build_content()
        self.refresh_tables()
        if self.runners:
            self.log(self.t("detected", n=len(self.runners)))

    def refresh_tables(self):
        r = self.current()
        if not r or not hasattr(self, "slot_tree") or not self.slot_tree.winfo_exists():
            return
        self.slot_tree.delete(*self.slot_tree.get_children())
        slots = core.list_slots(r.saves_dir)
        for s in slots:
            self.slot_tree.insert("", "end", text=s.name, values=(fmt_time(s.mtime), human_size(s.size)))
        self.slot_tree.configure(height=max(2, min(len(slots), 5)))
        self.slot_hdr.count.configure(text=str(len(slots)))

        self.bk_tree.delete(*self.bk_tree.get_children())
        backups = core.list_backups(self.bk_dir(r))
        for p in backups:
            meta = core.read_backup_meta(p)
            kind = core.backup_kind(p, meta)
            label = meta.get("note") or p.stem
            self.bk_tree.insert("", "end", iid=str(p), text=label,
                                values=(fmt_time(p.stat().st_mtime), self.t("kind_" + kind),
                                        len(meta.get("slots", [])) or "–", human_size(p.stat().st_size)),
                                tags=("muted",) if kind == "auto" else ())
        self.tab_labels["backups"][1].configure(text=str(len(backups)))
        self.refresh_library()
        self._render_sidebar()

    def refresh_library(self):
        if not hasattr(self, "lib_tree") or not self.lib_tree.winfo_exists():
            return
        entries = library.list_library(self.backup_root)
        q = self.lib_q.get().strip().lower()
        self.lib_tree.delete(*self.lib_tree.get_children())
        shown = 0
        for e in entries:
            hay = " ".join(str(e.get(k, "")) for k in ("note", "label", "slot", "source")).lower()
            if q and q not in hay:
                continue
            slot = self.t("lib_auto") if library.is_autosave(e) else (e.get("slot") or "?")
            src = (e.get("source") or "").split(" (")[0].split(" / ")[0]
            self.lib_tree.insert("", "end", iid=str(e["path"]), text=e.get("note") or self.t("lib_no_note"),
                                 values=(e.get("label", ""), library.fmt_time(e.get("save_time", 0)),
                                         f"{e.get('completion', 0):.1f}%", slot, src),
                                 tags=() if e.get("note") else ("muted",))
            shown += 1
        self.tab_labels["library"][1].configure(text=str(len(entries)) if not q else f"{shown}/{len(entries)}")

    # ------------------------------------------------------------------ background work
    def run_bg(self, op: str, fn, on_done=None):
        if self.busy:
            messagebox.showinfo(self.t("app"), self.t("busy"))
            return
        self.busy = True
        self.configure(cursor="watch")
        self.log(f"{op}…")

        def work():
            try:
                self.msgq.put(("ok", on_done, fn()))
            except Exception as e:  # noqa: BLE001
                self.msgq.put(("err", op, e))

        threading.Thread(target=work, daemon=True).start()

    def _poll_queue(self):
        try:
            while True:
                kind, a, b = self.msgq.get_nowait()
                if kind == "scan":
                    self._scanning = False
                    if self.scan_lbl.winfo_exists():
                        self.scan_lbl.configure(text=self.t("rescan"))
                    self._remember(b)
                    self.refresh_runners()
                    self.log(self.t("scan_done", n=len(self.runners)))
                    continue
                self.busy = False
                self.configure(cursor="")
                self.refresh_tables()
                if kind == "ok":
                    if a:
                        a(b)
                else:
                    self.log(f"{self.t('failed', a=a)}: {b}")
                    messagebox.showerror(self.t("failed", a=a), str(b))
        except queue.Empty:
            pass
        self.after(200, self._poll_queue)

    # ------------------------------------------------------------------ dialogs
    def _dialog(self, title) -> tk.Toplevel:
        d = tk.Toplevel(self, bg=SURFACE)
        d.title(title)
        d.transient(self)
        d.resizable(False, False)
        d.grab_set()
        return d

    def _place(self, d):
        d.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - d.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - d.winfo_reqheight()) // 3
        d.geometry(f"+{x}+{y}")

    def _buttons(self, d, ok_text, on_ok):
        row = tk.Frame(d, bg=SURFACE)
        row.pack(fill="x", padx=24, pady=(4, 20))
        ttk.Button(row, text=ok_text, style="Accent.TButton", command=on_ok).pack(side="right")
        ttk.Button(row, text=self.t("cancel"), style="Plain.TButton", command=d.destroy).pack(side="right", padx=8)
        d.bind("<Escape>", lambda e: d.destroy())

    def ask_text(self, title, prompt, initial="") -> str | None:
        d = self._dialog(title)
        result = {"v": None}
        tk.Label(d, text=prompt, bg=SURFACE, fg=TEXT, font=self.f(10), anchor="w").pack(fill="x", padx=24, pady=(20, 8))
        var = tk.StringVar(value=initial)
        e = ttk.Entry(d, textvariable=var, width=42, font=self.f(10))
        e.pack(padx=24, pady=(0, 16))
        e.focus_set()
        e.select_range(0, "end")

        def ok():
            result["v"] = var.get().strip()
            d.destroy()

        d.bind("<Return>", lambda ev: ok())
        self._buttons(d, self.t("ok"), ok)
        self._place(d)
        self.wait_window(d)
        return result["v"]

    # ------------------------------------------------------------------ actions
    def do_export(self):
        r = self.current()
        if not r:
            return
        note = self.ask_text(self.t("note_title"), self.t("note_prompt"))
        if note is None:
            return
        inc = self.cfg["include_storage"]

        def done(path):
            self.log(self.t("exported", p=path.name))
            if messagebox.askyesno(self.t("done"), self.t("exported_q", p=path)):
                os.startfile(path.parent)

        self.run_bg(self.t("op_export"), lambda: core.export_saves(r, self.bk_dir(r), note, inc), done)

    def _confirm_import(self, src: Path, r: core.Runner) -> bool:
        running = core.running_emulators()
        if running:
            messagebox.showwarning(self.t("close_game"), self.t("close_game_body", p=", ".join(running)))
            return False
        try:
            info = core.inspect_archive(src)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(self.t("failed", a=self.t("op_import")), str(e))
            return False
        meta = info["meta"]
        lines = [self.t("ci_source", x=src.name)]
        if meta:
            lines.append(self.t("ci_from", x=f"{meta.get('runner_name', meta.get('runner', '?'))}  {meta.get('created', '')}  {meta.get('note', '')}".rstrip()))
        lines.append(self.t("ci_slots", n=len(info["slots"])))
        lines += ["   " + s for s in info["slots"][:8]]
        if len(info["slots"]) > 8:
            lines.append(self.t("ci_more", n=len(info["slots"])))
        lines += ["", self.t("ci_target", x=r.short_name),
                  self.t("ci_replace") if self.cfg["import_mode"] == "replace" else self.t("ci_merge"),
                  self.t("ci_backup"), "", self.t("ci_go")]
        return messagebox.askyesno(self.t("confirm_import"), "\n".join(lines), icon="warning")

    def _import(self, src: Path, r: core.Runner, after=None):
        if not self._confirm_import(src, r):
            return
        mode, inc = self.cfg["import_mode"], self.cfg["include_storage"]

        def done(res):
            pre, n = res
            text = self.t("imported", n=n, r=r.short_name)
            self.log(text)
            self.auto_state.pop(str(r.data_dir), None)
            if after:
                after()
            extra = ("\n" + self.t("imported_pre", p=pre.name)) if pre else ""
            messagebox.showinfo(self.t("done"), text + extra + "\n\n" + self.t("imported_tip"))

        self.run_bg(self.t("op_import"), lambda: core.import_saves(src, r, self.bk_dir(r), mode, inc), done)

    def do_import_file(self):
        r = self.current()
        if not r:
            return
        path = filedialog.askopenfilename(title=self.t("pick_zip"),
                                          filetypes=[(self.t("zip_types"), "*.zip"), (self.t("all_files"), "*.*")])
        if not path:
            if messagebox.askyesno(self.t("app"), self.t("use_folder_q")):
                path = filedialog.askdirectory(title=self.t("pick_folder"))
            if not path:
                return
        self._import(Path(path), r)

    def do_restore_selected(self):
        r = self.current()
        sel = self.bk_tree.selection() if r else ()
        if not sel:
            return messagebox.showinfo(self.t("app"), self.t("select_backup"))
        self._import(Path(sel[0]), r)

    def do_migrate(self):
        src = self.current()
        if not src:
            return
        others = [x for x in self.runners if x is not src] + core.empty_targets(self.runners)
        d = self._dialog(self.t("migrate_title"))
        def title(r):
            return r.short_name.split(" (")[0] if r.key.startswith(("portable-", "picked-")) else r.short_name

        tk.Label(d, text=self.t("migrate_body", r=title(src)), bg=SURFACE, fg=TEXT, font=self.f(10, "bold"),
                 anchor="w").pack(fill="x", padx=24, pady=(20, 4))
        tk.Label(d, text=self.t("migrate_note"), bg=SURFACE, fg=MUTED, font=self.f(9), anchor="w", justify="left",
                 wraplength=int(self.winfo_fpixels("12c"))).pack(fill="x", padx=24, pady=(0, 12))

        # scrollable list: there can be a dozen targets with XSEmu installed
        box = tk.Frame(d, bg=SURFACE)
        box.pack(fill="both", padx=24)
        canvas = tk.Canvas(box, bg=SURFACE, highlightthickness=0, width=int(self.winfo_fpixels("12c")))
        inner = tk.Frame(canvas, bg=SURFACE)
        canvas.create_window((0, 0), window=inner, anchor="nw")
        var = tk.IntVar(value=0)
        for i, o in enumerate(others):
            row = tk.Frame(inner, bg=SURFACE)
            row.pack(fill="x", pady=3, anchor="w")
            n = len(core.list_slots(o.saves_dir))
            state = self.t("n_save" if n == 1 else "n_saves", n=n) if n else self.t("no_saves_yet")
            ttk.Radiobutton(row, text=f"{title(o)}   ·   {state}", value=i, variable=var).pack(anchor="w")
            tk.Label(row, text=elide(str(o.data_dir), 64), bg=SURFACE, fg=MUTED, font=self.f(8)).pack(anchor="w", padx=(26, 0))
        inner.update_idletasks()
        h = min(inner.winfo_reqheight(), int(self.winfo_fpixels("9c")))
        canvas.configure(height=max(h, 1), scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
        canvas.pack(side="left", fill="both", expand=True)
        if inner.winfo_reqheight() > h:
            sb = ttk.Scrollbar(box, orient="vertical", command=canvas.yview)
            canvas.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-e.delta // 120, "units"))
            d.bind("<Destroy>", lambda e: canvas.unbind_all("<MouseWheel>"))
        if not others:
            tk.Label(inner, text=self.t("no_targets"), bg=SURFACE, fg=MUTED, font=self.f(9)).pack(anchor="w")

        def after_copy(dst):
            # a folder picked by hand, or a runner that had no saves yet, should show up from now on
            if not any(core._norm(r.data_dir) == core._norm(dst.data_dir) for r in self.runners):
                self._remember([dst.data_dir])
            self.refresh_runners()

        def go(dst=None):
            if dst is None:
                if not others:
                    return
                dst = others[var.get()]
            d.destroy()
            self._import(src.title_dir, dst, after=lambda: after_copy(dst))

        def pick():
            folder = filedialog.askdirectory(parent=d, title=self.t("pick_target"))
            if not folder:
                return
            data = core.target_from_folder(Path(folder))
            if core._norm(data) == core._norm(src.data_dir):
                return
            go(core.Runner("picked-" + core.hashlib.sha1(core._norm(data).encode()).hexdigest()[:8],
                           core.guess_portable_name(data), data))

        row = tk.Frame(d, bg=SURFACE)
        row.pack(fill="x", padx=24, pady=(10, 0))
        link = tk.Label(row, text=self.t("other_folder"), bg=SURFACE, fg=ACCENT, font=self.f(9), cursor="hand2")
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda e: pick())
        tk.Frame(d, bg=SURFACE, height=12).pack()
        self._buttons(d, self.t("migrate_go"), go)
        self._place(d)

    # ------------------------------------------------------------------ chapter select
    def do_chapters(self, refresh_parts: bool = False):
        r = self.current()
        if not r:
            return
        if not chapters.find_node():
            if messagebox.askyesno(self.t("ch_title"), self.t("ch_need_node")):
                webbrowser.open(chapters.EDITOR_URL)
            return
        if refresh_parts or not chapters.editor_ready():
            if not messagebox.askyesno(self.t("ch_title"), self.t("ch_download_q")):
                return
            self.run_bg(self.t("op_download"), chapters.download_editor, lambda _: self.after(50, self.do_chapters))
            return

        def opened(info):
            ChapterDialog(self, r, info)

        def read():
            try:
                return chapters.info(r)
            except chapters.ChapterError as e:
                if str(e) == "nosave":
                    raise chapters.ChapterError(self.t("ch_nosave"))
                raise

        self.run_bg(self.t("op_read_story"), read, opened)

    def rename_backup(self):
        sel = self.bk_tree.selection()
        if not sel:
            return messagebox.showinfo(self.t("app"), self.t("select_backup"))
        p = Path(sel[0])
        new = self.ask_text(self.t("rename_title"), self.t("rename_prompt"), p.stem)
        if new:
            new = "".join(c for c in new if c not in '\\/:*?"<>|').strip()
            if new and new != p.stem:
                p.rename(p.with_name(new + ".zip"))
                self.refresh_tables()

    def delete_backup(self):
        sel = self.bk_tree.selection()
        if not sel:
            return messagebox.showinfo(self.t("app"), self.t("select_backup"))
        if messagebox.askyesno(self.t("delete"), self.t("delete_q", n=len(sel)), icon="warning"):
            for s in sel:
                try:
                    Path(s).unlink()
                except OSError as e:
                    self.log(str(e))
            self.refresh_tables()

    def add_custom_dir(self):
        d = filedialog.askdirectory(title=self.t("pick_data"))
        if not d:
            return
        found = core.detect_runners([d])
        if not found:
            return messagebox.showerror(self.t("not_data_t"), self.t("not_data"))
        if d not in self.cfg["custom_dirs"]:
            self.cfg["custom_dirs"].append(d)
            core.save_config(self.cfg)
        target = core._norm(core.normalize_data_dir(Path(d)))
        self.runners = core.detect_runners(self.cfg["custom_dirs"], self.cfg["found_dirs"])
        for r in self.runners:
            if core._norm(r.data_dir) == target:
                self.sel_key = r.key
        self.refresh_runners()

    def remove_custom_dir(self):
        r = self.current()
        if not r or not r.custom:
            return
        keep = core._norm(r.data_dir)
        self.cfg["custom_dirs"] = [d for d in self.cfg["custom_dirs"]
                                   if core._norm(core.normalize_data_dir(Path(d))) != keep]
        core.save_config(self.cfg)
        self.sel_key = None
        self.refresh_runners()

    def open_saves_dir(self):
        r = self.current()
        if r:
            os.startfile(r.saves_dir if r.saves_dir.is_dir() else r.title_dir)

    def open_backup_dir(self):
        r = self.current()
        d = self.bk_dir(r) if r else self.backup_root
        d.mkdir(parents=True, exist_ok=True)
        os.startfile(d)

    # ------------------------------------------------------------------ save library
    def open_lib_dir(self):
        d = library.library_dir(self.backup_root)
        d.mkdir(parents=True, exist_ok=True)
        os.startfile(d)

    def _lib_selected(self) -> list[Path]:
        return [Path(s) for s in self.lib_tree.selection()]

    def do_lib_add(self):
        r = self.current()
        if not r:
            return
        slots = library.story_slots(r.saves_dir)
        if not slots:
            return messagebox.showinfo(self.t("library"), self.t("lib_none"))
        d = self._dialog(self.t("lib_add_title"))
        tk.Label(d, text=self.t("lib_add_body", r=r.short_name), bg=SURFACE, fg=TEXT, font=self.f(10, "bold"),
                 anchor="w").pack(fill="x", padx=24, pady=(20, 8))
        picks = []
        for i, s in enumerate(slots):
            v = tk.BooleanVar(value=i == 0)
            picks.append((v, s))
            row = tk.Frame(d, bg=SURFACE)
            row.pack(fill="x", padx=24, pady=2)
            ttk.Checkbutton(row, text=s["label"] or s["slot"], variable=v).pack(anchor="w")
            info = f"{library.fmt_time(s['save_time'])}  ·  {s['completion']:.1f}%  ·  {s['slot']}"
            tk.Label(row, text=info, bg=SURFACE, fg=MUTED, font=self.f(8)).pack(anchor="w", padx=(26, 0))
        tk.Label(d, text=self.t("lib_note_prompt"), bg=SURFACE, fg=MUTED, font=self.f(9), anchor="w").pack(fill="x", padx=24, pady=(14, 4))
        note = tk.StringVar()
        e = ttk.Entry(d, textvariable=note, width=44, font=self.f(10))
        e.pack(padx=24, pady=(0, 14), anchor="w")
        e.focus_set()

        def ok():
            chosen = [s["container"] for v, s in picks if v.get()]
            if not chosen:
                return
            d.destroy()
            text = note.get().strip()

            def done(paths):
                self.log(self.t("lib_added", n=len(paths)))
                self.switch_lower("library")

            self.run_bg(self.t("op_lib_add"), lambda: library.add_from_runner(self.backup_root, r, chosen, text), done)

        d.bind("<Return>", lambda ev: ok())
        self._buttons(d, self.t("lib_add_ok"), ok)
        self._place(d)

    def do_lib_replace(self):
        r = self.current()
        sel = self._lib_selected() if r else []
        if not sel:
            return messagebox.showinfo(self.t("library"), self.t("lib_pick"))
        path = sel[0]
        e = library.read_meta(path)
        running = core.running_emulators()
        if running:
            return messagebox.showwarning(self.t("close_game"), self.t("close_game_body", p=", ".join(running)))
        q = self.t("lib_replace_q", r=r.short_name, note=e.get("note") or self.t("lib_no_note"), label=e.get("label", ""),
                   time=library.fmt_time(e.get("save_time", 0)), pct=f"{e.get('completion', 0):.1f}", slot=e.get("slot", "?"))
        if not messagebox.askyesno(self.t("lib_replace"), q, icon="warning"):
            return
        inc = self.cfg["include_storage"]

        def done(res):
            self.log(f"{self.t('lib_replace')}: {e.get('note') or e.get('label')} → {r.short_name}")
            self.auto_state.pop(str(r.data_dir), None)
            msg = self.t("lib_replaced", slot=e.get("slot", "?"), b=res["backup"].name if res.get("backup") else "–",
                         label=e.get("label", ""), time=library.fmt_time(e.get("save_time", 0)))
            if library.is_autosave(e):
                msg += self.t("lib_replaced_auto")
            messagebox.showinfo(self.t("done"), msg)

        self.run_bg(self.t("op_lib_replace"), lambda: library.replace_into(path, r, self.bk_dir(r), inc), done)

    def do_lib_note(self):
        sel = self._lib_selected()
        if not sel:
            return messagebox.showinfo(self.t("library"), self.t("lib_pick"))
        cur = library.read_meta(sel[0]).get("note", "")
        new = self.ask_text(self.t("lib_note"), self.t("lib_note_prompt"), cur)
        if new is None or new == cur:
            return
        for p in sel:
            library.set_note(p, new)
        self.refresh_library()
        for p in sel:
            if self.lib_tree.exists(str(p)):
                self.lib_tree.selection_add(str(p))

    def do_lib_delete(self):
        sel = self._lib_selected()
        if not sel:
            return messagebox.showinfo(self.t("library"), self.t("lib_pick"))
        if messagebox.askyesno(self.t("delete"), self.t("lib_delete_q", n=len(sel)), icon="warning"):
            for p in sel:
                try:
                    library.delete(p)
                except OSError as err:
                    self.log(str(err))
            self.refresh_library()

    def do_lib_import(self):
        files = filedialog.askopenfilenames(title=self.t("lib_import_title"),
                                            filetypes=[(self.t("zip_types"), "*.zip"), (self.t("all_files"), "*.*")])
        if not files:
            return

        def run():
            n = 0
            for f in files:
                n += len(library.add_from_archive(self.backup_root, Path(f)))
            return n

        def done(n):
            self.log(self.t("lib_imported", n=n, f=len(files)))
            self.switch_lower("library")
            messagebox.showinfo(self.t("library"), self.t("lib_imported", n=n, f=len(files)))

        self.run_bg(self.t("op_lib_import"), run, done)

    def toggle_lang(self):
        self.cfg["lang"] = core.LANG = "en" if core.LANG == "zh" else "zh"
        core.save_config(self.cfg)
        self._style()
        self._build()
        self._render_sidebar()
        self._build_content()
        self.refresh_tables()

    def open_log(self):
        d = tk.Toplevel(self, bg=SURFACE)
        d.title(self.t("log"))
        d.geometry("640x360")
        self.log_txt = tk.Text(d, bg=SURFACE, fg=TEXT, relief="flat", font=("Consolas", 9), padx=14, pady=12)
        self.log_txt.pack(fill="both", expand=True)
        self.log_txt.insert("end", "\n".join(self.logs) + "\n")
        self.log_txt.configure(state="disabled")
        self.log_txt.see("end")

    def open_settings(self):
        d = self._dialog(self.t("settings"))
        pad = dict(padx=24, anchor="w")

        def label(text, top=16):
            tk.Label(d, text=text, bg=SURFACE, fg=MUTED, font=self.f(9)).pack(pady=(top, 4), **pad)

        label(self.t("s_backup_dir"), top=20)
        row = tk.Frame(d, bg=SURFACE)
        row.pack(fill="x", padx=24)
        root_var = tk.StringVar(value=self.cfg["backup_root"])
        root_lbl = tk.Label(row, text=elide(root_var.get(), 60), bg=SURFACE, fg=TEXT, font=self.f(10))
        root_lbl.pack(side="left")

        def change():
            p = filedialog.askdirectory(parent=d, initialdir=root_var.get())
            if p:
                root_var.set(p)
                root_lbl.configure(text=elide(p, 60))

        ttk.Button(row, text=self.t("s_change"), style="Small.TButton", command=change).pack(side="left", padx=8)

        auto_var = tk.BooleanVar(value=self.cfg["auto_enabled"])
        tk.Frame(d, bg=SURFACE, height=10).pack()
        ttk.Checkbutton(d, text=self.t("s_auto"), variable=auto_var).pack(pady=(8, 6), **pad)
        grid = tk.Frame(d, bg=SURFACE)
        grid.pack(fill="x", padx=(48, 24))
        min_var = tk.IntVar(value=self.cfg["auto_minutes"])
        keep_var = tk.IntVar(value=self.cfg["auto_keep"])
        for i, (txt, var, hi) in enumerate(((self.t("s_interval"), min_var, 240), (self.t("s_keep"), keep_var, 999))):
            tk.Label(grid, text=txt, bg=SURFACE, fg=TEXT, font=self.f(10)).grid(row=i, column=0, sticky="w", pady=3)
            ttk.Spinbox(grid, from_=1, to=hi, width=6, textvariable=var).grid(row=i, column=1, sticky="w", padx=12)

        storage_var = tk.BooleanVar(value=self.cfg["include_storage"])
        ttk.Checkbutton(d, text=self.t("s_storage"), variable=storage_var).pack(pady=(16, 0), **pad)

        label(self.t("s_mode"))
        mode_var = tk.StringVar(value=self.cfg["import_mode"])
        ttk.Radiobutton(d, text=self.t("s_replace"), value="replace", variable=mode_var).pack(pady=2, **pad)
        ttk.Radiobutton(d, text=self.t("s_merge"), value="merge", variable=mode_var).pack(pady=2, **pad)
        tk.Frame(d, bg=SURFACE, height=14).pack()

        def save():
            try:
                self.cfg.update(backup_root=root_var.get(), auto_enabled=auto_var.get(),
                                auto_minutes=max(1, int(min_var.get())), auto_keep=max(1, int(keep_var.get())),
                                include_storage=storage_var.get(), import_mode=mode_var.get())
            except (tk.TclError, ValueError):
                return
            core.save_config(self.cfg)
            d.destroy()
            self._update_auto_label()
            self.refresh_tables()

        self._buttons(d, self.t("s_save"), save)
        self._place(d)

    # ------------------------------------------------------------------ auto backup
    def _auto_tick(self):
        try:
            # a game started after this app: pick up its data folder
            known = {core._norm(r.data_dir) for r in self.runners}
            if any(core._norm(d) not in known for d in core.running_emulator_dirs()):
                self.refresh_runners()
            if self.cfg["auto_enabled"] and not self.busy:
                self._auto_check()
        finally:
            self.after(AUTO_CHECK_MS, self._auto_tick)

    def _auto_check(self):
        interval = max(1, int(self.cfg["auto_minutes"])) * 60
        keep = max(1, int(self.cfg["auto_keep"]))
        for r in self.runners:
            key = str(r.data_dir)
            fp = core.saves_fingerprint(r.saves_dir)
            st = self.auto_state.setdefault(key, {"fp": fp, "stable": 0, "last": 0.0, "backed": fp})
            if not fp:
                continue
            if fp != st["fp"]:
                st["fp"], st["stable"] = fp, 0  # still being written; wait until it settles
                continue
            st["stable"] += 1
            if fp != st["backed"] and st["stable"] >= 2 and time.time() - st["last"] >= interval:
                try:
                    out = core.export_saves(r, self.bk_dir(r), include_storage=self.cfg["include_storage"], kind="auto")
                    core.prune_auto_backups(self.bk_dir(r), keep)
                    st["backed"], st["last"] = fp, time.time()
                    self.log(self.t("auto_done", r=r.short_name, p=out.name))
                    if r is self.current():
                        self.refresh_tables()
                except Exception as e:  # noqa: BLE001
                    self.log(self.t("auto_fail", e=e))


STATE_ORDER = {"done": 0, "on offer": 1, "not yet": 2, "cut off": 3}


def clean_title(s: str) -> str | None:
    """The engine names a pass like `mtl_pain "Slam Dunk"` or `"0f9ed9c2"` (no name): keep the name only."""
    m = re.search(r'"([^"]+)"', s or "")
    name = (m.group(1) if m else (s or "")).strip()
    return None if not name or re.fullmatch(r"[0-9a-fA-F]{8}", name) else name


class ChapterDialog:
    """Pick a chapter or a mission, preview what the editor's story skip does, then apply it."""

    def __init__(self, app: "App", runner: core.Runner, info: dict):
        self.app, self.r = app, runner
        self.t, self.f = app.t, app.f
        self.planned = None          # the action last previewed (json), Apply needs it
        self.d = d = app._dialog(self.t("ch_title"))
        self.width = int(app.winfo_fpixels("17c"))

        self.head = tk.Frame(d, bg=SURFACE)
        self.head.pack(fill="x", padx=24, pady=(18, 8))

        # tabs
        bar = tk.Frame(d, bg=SURFACE)
        bar.pack(fill="x", padx=24, pady=(4, 0))
        self.tab = tk.StringVar(value="ch")
        self.tab_btns = {}
        for key, label in (("ch", self.t("ch_tab_ch")), ("ms", self.t("ch_tab_ms"))):
            b = tk.Label(bar, text=label, bg=SURFACE, font=self.f(10, "bold"), cursor="hand2", padx=2, pady=6)
            b.pack(side="left", padx=(0, 18))
            b.bind("<Button-1>", lambda e, k=key: self.show_tab(k))
            self.tab_btns[key] = b
        tk.Frame(d, bg=BORDER, height=1).pack(fill="x", padx=24)
        self.body = tk.Frame(d, bg=SURFACE, height=int(app.winfo_fpixels("7.2c")), width=self.width)
        self.body.pack(fill="x", padx=24, pady=(8, 4))
        self.body.pack_propagate(False)
        self.ch_frame = tk.Frame(self.body, bg=SURFACE)
        self.ms_frame = tk.Frame(self.body, bg=SURFACE)

        # preview
        pvbox = tk.Frame(d, bg="#fafafa", highlightthickness=1, highlightbackground=BORDER)
        pvbox.pack(fill="x", padx=24, pady=(6, 0))
        self.pv = tk.Text(pvbox, height=12, wrap="word", bg="#fafafa", fg=TEXT, relief="flat", font=self.f(9),
                          padx=12, pady=10, highlightthickness=0, width=10)
        pvsb = ttk.Scrollbar(pvbox, orient="vertical", command=self.pv.yview)
        self.pv.configure(yscrollcommand=pvsb.set)
        pvsb.pack(side="right", fill="y")
        self.pv.pack(side="left", fill="x", expand=True)
        self.pvbox = pvbox
        self.pv.tag_configure("b", font=self.f(9, "bold"))
        self.pv.tag_configure("warn", foreground="#a1401b")
        self.past_var = tk.BooleanVar(value=False)
        self.past = ttk.Checkbutton(d, variable=self.past_var, command=self.preview)

        foot = tk.Frame(d, bg=SURFACE)
        foot.pack(side="bottom", fill="x", padx=24, pady=(10, 18))
        src = chapters.editor_info()
        tk.Label(foot, text=self.t("ch_source", v=src.get("fetched", "?")), bg=SURFACE, fg=MUTED, font=self.f(8)).pack(side="left")
        upd = tk.Label(foot, text=self.t("ch_update"), bg=SURFACE, fg=ACCENT, font=self.f(8), cursor="hand2")
        upd.pack(side="left", padx=(8, 0))
        upd.bind("<Button-1>", lambda e: (d.destroy(), app.do_chapters(refresh_parts=True)))
        ttk.Button(foot, text=self.t("cancel"), style="Plain.TButton", command=d.destroy).pack(side="right")
        self.apply_btn = ttk.Button(foot, text=self.t("op_apply"), style="Accent.TButton", command=self.apply)
        self.apply_btn.pack(side="right", padx=8)
        ttk.Button(foot, text=self.t("op_preview"), style="Plain.TButton", command=self.preview).pack(side="right")
        d.bind("<Escape>", lambda e: d.destroy())

        self.load(info)
        self.show_tab("ch")
        app._place(d)

    # ------------------------------------------------------------ data
    def load(self, info: dict):
        self.info = info
        m = re.match(r"^\((.+?)\)", info.get("label") or "")
        self.prefix = m.group(1) if m else None
        self.where = info["where"]
        self.chapters = info["chapters"]
        self.build_head()
        self.build_chapters()
        self.build_missions()
        self.reset_preview()

    def ch_name(self, n: int) -> str:
        title = self.chapters[n - 1]["title"]
        return title.split(": ", 1)[1] if ": " in title else title

    def build_head(self):
        for w in self.head.winfo_children():
            w.destroy()
        ch = self.where["ch"]
        big = self.t("ch_done_all") if ch >= 6 else f"{self.t('ch_n', n=ch)} · {self.ch_name(ch)}"
        tk.Label(self.head, text=self.t("ch_now"), bg=SURFACE, fg=MUTED, font=self.f(9)).pack(anchor="w")
        tk.Label(self.head, text=big, bg=SURFACE, fg=TEXT, font=self.f(15, "bold")).pack(anchor="w")
        nxt = self.t("ch_next", t=self.where["next"]) if self.where.get("next") else ""
        tk.Label(self.head, text=self.t("ch_sub", label=self.info.get("label"), slot=self.info.get("slot"), nxt=nxt),
                 bg=SURFACE, fg=MUTED, font=self.f(9), wraplength=self.width, justify="left").pack(anchor="w", pady=(2, 0))

    def build_chapters(self):
        for w in self.ch_frame.winfo_children():
            w.destroy()
        ch = self.where["ch"]
        self.ch_var = tk.StringVar(value="")
        for c in self.chapters:
            n = c["n"]
            rel = self.t("ch_fwd") if n > ch or (n == 1 and ch == 1) else self.t("ch_cur") if n == ch else self.t("ch_back")
            row = tk.Frame(self.ch_frame, bg=SURFACE)
            row.pack(fill="x", pady=2)
            ttk.Radiobutton(row, text=self.t("ch_row", n=n, t=self.ch_name(n)), value=f"c{n}", variable=self.ch_var,
                            command=self.reset_preview).pack(side="left")
            tk.Label(row, text=rel, bg=SURFACE, fg=ACCENT if n > ch else MUTED, font=self.f(9)).pack(side="right")
            if c.get("self") and n > ch:
                tk.Label(self.ch_frame, text=self.t("ch_self", t=c["self"]["title"]), bg=SURFACE, fg=MUTED,
                         font=self.f(8)).pack(anchor="w", padx=(28, 0))
        row = tk.Frame(self.ch_frame, bg=SURFACE)
        row.pack(fill="x", pady=(6, 2))
        rb = ttk.Radiobutton(row, text=self.t("ch_end"), value="end", variable=self.ch_var, command=self.reset_preview)
        rb.pack(side="left")
        if ch >= 6:
            rb.state(["disabled"])
        self.ending = tk.StringVar(value=self.t("ch_end_a"))
        cb = ttk.Combobox(row, textvariable=self.ending, state="readonly", width=26,
                          values=[self.t("ch_end_a"), self.t("ch_end_b")])
        cb.pack(side="right")
        cb.bind("<<ComboboxSelected>>", lambda e: self.reset_preview())
        tk.Label(row, text=self.t("ch_ending"), bg=SURFACE, fg=MUTED, font=self.f(9)).pack(side="right", padx=6)

    def folded_missions(self) -> list[dict]:
        """One row per (chapter, title): variants of one chain step are one mission to the player."""
        rows: dict = {}
        for m in self.info["missions"]:
            if not self.side_var.get() and not m["story"]:
                continue
            key = (m["chapter"], m["title"])
            old = rows.get(key)
            if old is None or STATE_ORDER[m["state"]] < STATE_ORDER[old["state"]]:
                rows[key] = m
        return list(rows.values())

    def build_missions(self):
        for w in self.ms_frame.winfo_children():
            w.destroy()
        top = tk.Frame(self.ms_frame, bg=SURFACE)
        top.pack(fill="x", pady=(0, 6))
        self.filter = tk.StringVar(value=self.t("ms_all"))
        opts = [self.t("ms_all")] + [self.t("ch_n", n=c["n"]) for c in self.chapters]
        fc = ttk.Combobox(top, textvariable=self.filter, state="readonly", width=14, values=opts)
        fc.pack(side="left")
        fc.bind("<<ComboboxSelected>>", lambda e: self.fill_missions())
        self.side_var = getattr(self, "side_var", tk.BooleanVar(value=False))
        ttk.Checkbutton(top, text=self.t("ms_side"), variable=self.side_var, command=self.fill_missions).pack(side="left", padx=12)
        box = tk.Frame(self.ms_frame, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        box.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(box, style="Clean.Treeview", columns=("ch", "state", "do"), show="tree headings",
                                 selectmode="browse")
        self.tree.heading("#0", text=self.t("ms_col_title"), anchor="w")
        self.tree.column("#0", width=int(self.width * 0.46), anchor="w")
        for col, key, w in (("ch", "ms_col_ch", 0.09), ("state", "ms_col_state", 0.16), ("do", "ms_col_do", 0.22)):
            self.tree.heading(col, text=self.t(key), anchor="w")
            self.tree.column(col, width=int(self.width * w), anchor="w")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.tag_configure("off", foreground=MUTED)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.reset_preview())
        self.fill_missions()

    def fill_missions(self):
        self.tree.delete(*self.tree.get_children())
        want = self.filter.get()
        for m in self.folded_missions():
            if want != self.t("ms_all") and want != self.t("ch_n", n=m["chapter"]):
                continue
            st = m["state"]
            do = ("do_back" if m["canBack"] else "do_none") if st == "done" else \
                 "do_complete" if st == "on offer" else "do_skip" if st == "not yet" else "do_none"
            self.tree.insert("", "end", iid=m["node"], text=m["title"],
                             values=(m["chapter"] or "–", self.t("st_" + st), self.t(do)), tags=("off",) if do == "do_none" else ())
        self.reset_preview()

    # ------------------------------------------------------------ ui state
    def show_tab(self, key: str):
        self.tab.set(key)
        for k, b in self.tab_btns.items():
            b.configure(fg=TEXT if k == key else MUTED)
        self.ch_frame.pack_forget()
        self.ms_frame.pack_forget()
        (self.ch_frame if key == "ch" else self.ms_frame).pack(fill="both", expand=True)
        self.reset_preview()

    def action(self) -> dict | None:
        if self.tab.get() == "ch":
            v = self.ch_var.get()
            if not v:
                return None
            a = {"kind": "end", "ending": "B" if self.ending.get() == self.t("ch_end_b") else "A"} if v == "end" \
                else {"kind": "chapter", "n": int(v[1:])}
        else:
            sel = self.tree.selection()
            if not sel or "off" in self.tree.item(sel[0], "tags"):
                return None
            a = {"kind": "mission", "node": sel[0], "ending": "B" if self.ending.get() == self.t("ch_end_b") else "A"}
        if self.past_var.get():
            a["passTarget"] = True
        if self.prefix:
            a["labelPrefix"] = self.prefix
        return a

    def describe(self, a: dict) -> str:
        if a["kind"] == "chapter":
            return self.t("ch_row", n=a["n"], t=self.ch_name(a["n"]))
        if a["kind"] == "end":
            return f"{self.t('ch_end')} · {self.ending.get()}"
        item = self.tree.item(a["node"])
        return f"{item['values'][2]}: {item['text']}"

    def set_preview(self, parts: list[tuple[str, str]]):
        self.pv.configure(state="normal")
        self.pv.delete("1.0", "end")
        for text, tag in parts:
            self.pv.insert("end", text, tag)
        self.pv.configure(state="disabled")

    def reset_preview(self):
        self.planned = None
        if hasattr(self, "apply_btn"):
            self.apply_btn.state(["disabled"])
        if hasattr(self, "pv"):
            self.past_var.set(False)  # "skip past it" belongs to the target it was offered for
            self.past.pack_forget()
            self.set_preview([(self.t("pv_pick"), "")])

    # ------------------------------------------------------------ actions
    def preview(self):
        a = self.action()
        if a is None:
            return self.set_preview([(self.t("pv_pick"), "")])
        key = json.dumps(a, sort_keys=True)

        def run():
            try:
                return chapters.plan(self.r, a)
            except chapters.ChapterError as e:
                raise chapters.ChapterError(self.t("ch_failed_engine", e=e))

        self.app.run_bg(self.t("op_preview"), run, lambda res: self.show_plan(res, a, key))

    def show_plan(self, res: dict, a: dict, key: str):
        if not self.d.winfo_exists():
            return
        t = self.t
        parts = [(f"{t('pv_how_' + res['how'])} → {self.describe(a)}\n", "b")]
        if not res.get("changed"):
            parts.append((t("pv_nothing"), ""))
            self.set_preview(parts)
            return
        passes = res["passes"]
        named = [n for n in (clean_title(p) for p in passes) if n]
        named = list(dict.fromkeys(named))
        shown = ("、" if core.LANG == "zh" else ", ").join(named[:14]) + (" …" if len(named) > 14 else "")
        if len(passes) > len(named):
            shown += t("pv_unnamed", n=len(passes) - len(named))
        w = res["whereAfter"]
        where = t("ch_done_all") if w["ch"] >= 6 else f"{t('ch_n', n=w['ch'])} · {self.ch_name(w['ch'])}" + \
            (t("ch_next", t=w["next"]) if w.get("next") else "")
        parts += [(t("pv_passes", n=len(passes), x=shown) + "\n", ""), (t("pv_after", w=where) + "\n", "")]
        if res.get("onOffer"):
            parts.append((t("pv_offer", x=", ".join(res["onOffer"][:6])) + "\n", ""))
        parts.append((t("pv_pct", s=f"{res['storyPct']:.0f}", label=res["label"]) + "\n\n", ""))
        parts.append((t("pv_notes") + "\n", "b"))
        cash = t("pv_cash", c=f"{res['cash']:,}") if res.get("cash") else ""
        parts.append(("· " + t("pv_rewards", cash=cash) + "\n", ""))
        if res["how"] == "rewind":
            parts.append(("· " + t("pv_rewind") + "\n", "warn"))
        elif a["kind"] in ("chapter", "end"):
            parts.append(("· " + t("pv_tested") + "\n", ""))
        if res.get("self"):
            parts.append(("· " + t("pv_self", t=res["self"]["title"]) + "\n", "warn"))
        parts.append(("· " + t("pv_backup"), ""))
        self.set_preview(parts)
        # "skip past it": offered when the target starts by itself, kept while it is ticked
        if res.get("self") or a.get("passTarget"):
            title = res["self"]["title"] if res.get("self") else ""
            if title:
                self.past.configure(text=t("pv_self_past", t=title))
            self.past.pack(after=self.pvbox, anchor="w", padx=24, pady=(6, 0))
        else:
            self.past.pack_forget()
        self.planned = key
        self.apply_btn.state(["!disabled"])

    def apply(self):
        a = self.action()
        if a is None or json.dumps(a, sort_keys=True) != self.planned:
            return self.preview()
        if core.running_emulators():
            return messagebox.showwarning(self.t("close_game"), self.t("pv_close"), parent=self.d)
        if not messagebox.askyesno(self.t("ch_title"), self.t("ch_apply_q", what=self.describe(a)), parent=self.d):
            return
        app, r = self.app, self.r

        def run():
            res = chapters.apply(r, a, app.bk_dir(r), app.cfg["include_storage"])
            res["info"] = chapters.info(r)
            return res

        def done(res):
            app.log(f"{self.describe(a)} → {Path(res['written']).name if res.get('written') else '-'}")
            if res.get("written"):
                messagebox.showinfo(self.t("ch_title"), self.t("ch_applied", v=Path(res["written"]).parent.name + "\\" + Path(res["written"]).name,
                                                                 b=Path(res["backup"]).name, label=res["label"]), parent=self.d)
            if self.d.winfo_exists():
                self.load(res["info"])

        app.run_bg(self.t("op_apply"), run, done)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App().mainloop()


if __name__ == "__main__":
    main()
