# GTA VI 存档管理器 · GTA VI Save Manager

给在电脑上用 VIctory / larp 系运行器（VODKA、LarpCity、Darner、XSEmu、AmericasLauncher 等）玩 GTA VI 的人用的存档工具：
**随时导出、一键导入、在不同运行器之间转移存档、选择章节**，还有给存档需求更大的玩家准备的**存档库**
（不限数量、带备注和存档时间、列表里一键换回游戏）。中文 / English 界面。

A save tool for GTA VI on PC runners of the VIctory / larp family: back up, restore, move saves between runners, and pick a
chapter. Chinese and English UI. [English summary below](#english).

![主界面](docs/main_zh.png)

> 非官方工具，与 Rockstar Games、Take-Two 无关。本仓库不包含任何游戏文件、存档或密钥。
> Unofficial; not affiliated with Rockstar Games or Take-Two. This repository contains no game files, saves or keys.

## 下载

到 [Releases](../../releases) 下载 `GTA6SaveManager.exe`，双击运行，不用安装。

- 系统：Windows 10 / 11
- “选择章节”还需要 [Node.js](https://nodejs.org) 22 或更新版本；其他功能不需要。
- exe 没有数字签名，Windows SmartScreen 可能会拦一下：点“更多信息”→“仍要运行”。不放心的话可以按[下面的方法](#从源码运行--打包)自己打包。

## 功能

| | |
|---|---|
| **自动找到存档** | 打开就会列出这台电脑上所有运行器的存档目录，包括便携版（比如 `D:\Vodka\data`）。详见[怎么找到存档](#怎么找到存档)。 |
| **存档库** | 给存档需求更大的玩家：游戏只有 15 个手动存档位加 1 个自动存档，存档库可以存不限数量的进度，每条带备注、存档时间和完成度，双击就能换回游戏。详见[存档库](#存档库)。 |
| **导出存档** | 把存档打包成 zip，可以写备注（“第三章开始前”）。 |
| **导入存档** | 本工具导出的 zip、VIctory 的 F1 → EXPORT SAVE、网上下载的存档都能导入。只有 `SARC…` 文件夹的压缩包会自动放到正确位置。 |
| **转到其他运行器** | 比如 VODKA → XSEmu、LarpCity → Darner。目标还没存过档也可以。详见[存档互转](#存档互转)。 |
| **选择章节** | 跳到第 1～5 章开头、结局，或任意一个主线任务；可以往前跳，也可以往回退。详见[选择章节](#选择章节)。 |
| **自动备份** | 存档有变化时自动备份，可设置间隔和保留个数。 |
| **安全措施** | 每次导入、转移、跳章节前都会先自动备份；游戏还开着时不允许写入。 |

备份默认在 `文档\GTA6SaveManager\<运行器>\`，设置在 `%APPDATA%\GTA6SaveManager\config.json`。
界面里的路径会显示成 `%LOCALAPPDATA%` 这样的写法，截图求助时不会暴露你的 Windows 用户名。

## 存档库

**给存档需求更大的玩家。** 游戏只有 15 个手动存档位和 1 个会被不断覆盖的自动存档，而且不能重玩任务。
想在每个任务前、每个分支前都留一个档，存档位很快就不够用。存档库就是为这种情况准备的：

- **不限数量**：想存多少存多少，每条都会记下**备注**、**游戏存档时间**、读档时显示的名字、完成度、槽位和来自哪个运行器。
- **一键替换**：在列表里双击（或点“替换到游戏”），这条存档就会回到游戏里它原来的槽位，其他存档位不动。替换前会自动备份当前存档。
- **随时改备注、搜索**：按备注、读档名字、槽位或运行器搜索，几百条也能很快找到。
- **不会被覆盖**：库里的存档游戏碰不到。就算换回去的是自动存档位、之后被游戏自动保存覆盖了，库里那一份也还在。
- **跨运行器**：存档库是共用的，VODKA 里存的进度可以换到 LarpCity、Darner、XSEmu 里。
- **添加 zip**：本工具的备份、VIctory 的 F1 导出、网上下载的存档，都能直接加进存档库。

用法：先在游戏里正常存档（手动存档或自动存档都行），然后在存档管理器里点“存档库”→“存入存档库…”，勾选要存的进度，写个备注。
想回到那时候，就在列表里双击它，再进游戏从“载入游戏”里选。

几点说明：
- 存档原样存、原样放回，**不解密、不改动**，所以它会回到原来的槽位（比如自动存档位 SARC0015）。
- 游戏的“继续游戏”打开的是存档时间最新的那个存档；换回去的是旧存档时，请从“载入游戏”里手动选它。
- 存档库保存在 `文档\GTA6SaveManager\library\`，每条是一个 zip，可以直接拷给朋友，对方用“添加 zip…”就能加进自己的存档库。

## 选择章节

![选择章节](docs/chapters_zh.png)

- **按章节**：第 1～5 章开头和结局（结局可选 A：击毙 Méndez / B：接受交易）。比当前章靠后的是往前跳，靠前的是往回退。
- **按任务**：列出所有主线任务（可勾选显示支线）。还没到的“跳到这里”，正在可接的“直接完成”，已完成的“退回到这里”。
- **先预览再应用**：预览会列出要经过的任务、跳完之后在第几章、剧情进度、读档时显示的名字和注意事项，确认后才写入。
- 有些章节的第一个任务一读档就会自动开始（第 2、4、5 章），预览里会提醒，并可以选择“越过它”。
- 新存档写成存档位的下一个版本（`vN+1`），存档时间设为当前时间，游戏读档时会默认选它。

**实现方式**：这个功能用的是 [0x000NULL/gta6-save-editor](https://github.com/0x000NULL/gta6-save-editor)（MIT）自己的
解密、签名和剧情跳转代码。这些代码里带有从游戏中提取的存档加密表，所以**本工具不自带**：第一次使用时会弹窗征求同意，
再从作者网站下载编辑器页面（约 3 MB），取出 `savecore.js`、`wbsign.js`、`storyskip.js`、`storyflow.json` 存到
`%APPDATA%\GTA6SaveManager\editor\`。它们在 Node.js 的权限沙盒（`--permission`）里运行，只能读这几个文件和当前那一个存档文件夹，
不能写文件、开进程或联网；结果由 [skipper.js](skipper.js) 交回本工具，在你确认后写入。存档不会上传到任何地方。

**限制**（来自编辑器作者的说明）：
- 被跳过的任务**不发放奖励**：物品、车辆、解锁内容、联系人和剧情奖金都没有。
- 往前跳到第 2～5 章开头和结局，作者在 VIctory / larp 上实测能正常读档；**往回退还没在游戏里实测过**。
- 只适用于游戏版本 1.0.2.1。

没有 Node.js 的话，也可以直接用[网页版编辑器](https://projects.ethanaldrich.net/gta6-save-editor/editor.html)：
在网页里改好、下载 zip，再用“导入存档…”导回来。

## 存档互转

![转到其他运行器](docs/transfer_zh.png)

所有 PC 运行器底层都是 VIctory 或 larp，存档都是同一种容器结构：
`<data>\7952987A\saves\0009000000000001\00000000-0000-0000-0000-00007952987a\<存档位>\vN\{0,1,manifest}`。
这一点对照过各运行器自己的存档代码（larp / VODKA / Darner 的 `xgamesave.rs`、XSEmu 的 `SaveStore.cpp`），
XSEmu 自带的转移功能也是原样复制。所以转移就是逐字节复制，不改内容。

| 来源 → 目标 | 能否互转 | 说明 |
|---|---|---|
| VIctory 系 ↔ larp 系（VODKA、LarpCity、GIMZZY、MiniXS、larp-amd、Clancy、JAXE、Darner、ReVIctory、SandBar…） | ✅ | 结构相同 |
| 装在 XSEmu、AmericasLauncher、VILauncher、ViceLauncher 里的这些运行器 | ✅ | 启动器只决定文件夹放在哪 |
| Mandy (Leonida) | ✅ | 同一格式 |
| Whiplash | ⚠️ 未验证 | 也用 `7952987A` 文件夹，但默认位置没有公开，可以用“其他文件夹…”手动选 |
| XSEmu Core 旧版（XCL） | ❌ | 另一种布局，已停更 |
| Xbox 主机 / PS5 ↔ 电脑 | ❌ 本工具不做 | 要重写存档头和校验，PS5 还要先解密；可以用 GTA 6 Save to Anything 或 ViceHex |

两个细节：
- 新版 larp（VODKA、新 LarpCity）会在每个版本文件夹里多写一个 4 字节的 `blobs` 文件（数据块数量）。larp 读取时这个文件可有可无，
  VIctory / Darner 会忽略它，所以两个方向都不用改。
- 运行器只读**版本号最大**的 `vN`，并删除更旧的版本。所以合并导入时总是**整个存档位一起替换**，不会把旧版本放在新版本旁边。

## 怎么找到存档

存档目录按四层来找：

1. **已知目录表**（[catalog.py](catalog.py)），包括各运行器的环境变量。
2. **启动器配置**：读取 AmericasLauncher、XSEmu、VILauncher、ViceLauncher 和 VODKA 启动器的配置文件，找到你在里面自选的文件夹。
3. **正在运行的程序**：任何程序旁边（或 `bin\` 的上一层）有 `data\7952987A` 都会被认出来，表里没有的新分支也一样。
4. **扫描**：`%LOCALAPPDATA%`、`%APPDATA%`、桌面、下载、文档，以及各个磁盘的浅层目录和 `Games` 文件夹。找到的目录会被记住。

还是找不到的话，点“添加目录”手动选。

| 运行器 | 存档目录（data） | 环境变量 |
|---|---|---|
| VIctory、VIctory-NVIDIA、Foxhound、SandBar、VIctory-LITE、lowmem、xmem、rx580 等 VIctory 分支 | `%LOCALAPPDATA%\victory\data` | `VICTORY_DATA_DIR`、`VICTORY_HOME`、`DATA_DIR` |
| Darner（原 VIctory-NVIDIA） | `%LOCALAPPDATA%\darner\data` | `DARNER_DATA_DIR`、`DARNER_HOME` |
| larp、LarpCity、larpcity-neo、MiniXS、larp-amd、VODKA（直接运行 vodka.exe） | `%LOCALAPPDATA%\larp\data` | `LARP_DATA_DIR` |
| VODKA 启动器 | `%APPDATA%\app.skuza.vodka\data` | |
| vodka-rdna 启动器 | `%APPDATA%\app.vglalala.vodka-rdna\data` | |
| GIMZZY Larp | `%APPDATA%\GimzzyLarp\data` | |
| GIMZZY（AmericasLauncher 安装） | `%LOCALAPPDATA%\gimzzylarp\data` | |
| Larpcity Community / Larp-AMD / Original CNF（AmericasLauncher） | `%LOCALAPPDATA%\CNF-Larp-Community\data`、`CNF-Larp-AMD\data`、`CNF-Larp\data` | |
| ReVIctory | `%LOCALAPPDATA%\revictory\data` | |
| Clancy | `%LOCALAPPDATA%\clancy\data` | `CLANCY_DATA_DIR` |
| JAXE | `%LOCALAPPDATA%\jaxe\data` | `JAXE_DATA_DIR` |
| Vice-Tay | `%LOCALAPPDATA%\vice-tay\data` | |
| Kelvaroq | `%LOCALAPPDATA%\Kelvaroq\data` | |
| Mandy (Project Leonida) | `%LOCALAPPDATA%\Leonida\d3d12\data` | `LEONIDA_DATA_DIR` |
| victory-bogdy | `%LOCALAPPDATA%\VIctoryBogdy\data` | |
| JustCity | `%LOCALAPPDATA%\JustCity\data` | |
| kestrel-next | `%LOCALAPPDATA%\kestrel-next\data` | `KN_DATA_DIR` |
| Leila | `%LOCALAPPDATA%\Leila\data` | `LEILA_DATA_DIR` |
| ReVive (VictoryX) | `%LOCALAPPDATA%\VictoryX\game\data` | `VICTORYX_DATA_DIR` |
| XSEmu 启动器（每个运行器一个目录） | `%LOCALAPPDATA%\XSEmu\runners\<id>\data` | `XSEMU_RUNNERS_DIR` |
| AmericasLauncher 自带的运行器 | `%LOCALAPPDATA%\AmericasLauncher\<id>\data` | |
| VILauncher | `%LOCALAPPDATA%\VILauncher\data` | |
| 便携版（LarpCity、larp-amd、VODKA 的 play.cmd、MiniXS、Clancy、JAXE 独立包等） | 程序旁边的 `data\`；`bin\larp.exe` 的在包根目录 | |

<details>
<summary>收集到的全部项目（2026-12-13）</summary>

运行器（Windows）：VIctory, VIctory-NVIDIA, Darner, VODKA, vodka-rdna, larp (CNF), LarpCity / larp Community, larpcity-neo, larp-amd,
cnf-larp-arc-b580, larp-frontier, larp-gtx-edition, GIMZZY Larp, MiniXS, Clancy, JAXE, OceanDrive, DropItLikeItsHot, Bandaid, Foxhound,
ReVIctory, ReVictory-RDNA3, VIctory-SandBar, VIctory-LITE, victory-lowmem, victory-low-end, VIctory-xmem, VIctory-xmem-Nvidia,
VIctory-xmem-RDNA3, Valhalla-xmem, victory-rx580, victory-polaris, VIctory-Turing, VIctory-Intel-Arc, ArcLab, VIctory-NVIDIA-Lite,
victory-bogdy, JustCity, kestrel-next, Leila, ReVive (VictoryX), Mandy / Project Leonida, leonida-ce, Vice-Tay, Kelvaroq,
Whiplash (NVIDIA / AMD), Broadside-RT, SlaktarnVI, longroad, Port Gellhorn, deVIant, SixSeven, sixmoon, RAZDA4A-ENGINE, LinkoArts-build,
ScarlettPort, XCL, victory-fork (hyphen), KLBF Lab, VIctory-MA, VIvidia, Vesper, Miranda, Project Echidna, DexNom, VItoriaBr, marvis,
asda-nvidia, larp-dilih.

启动器 / 管理器：AmericasLauncher, XSEmu Launcher, ViceLauncher, VILauncher, MiniXS-Launcher, VIctory-Launcher, Classy, Ignition,
Launcher do Rafa。

表里没有单独列出的项目，要么沿用上表的共享目录（VIctory 分支用 `victory`，larp 分支用 `larp`），要么是便携版，会通过第 2～4 层找到。
不少项目已经被 DMCA 下架，第三方网站上的“更新版”请小心，常常是木马。
</details>

## 从源码运行 / 打包

需要 Python 3.10+（自带 tkinter），没有第三方依赖。

```powershell
py -3 app.py
```

打包成单个 exe（需要 `pip install pyinstaller`）：

```powershell
py -3 -m PyInstaller --noconfirm --onefile --windowed --name GTA6SaveManager --add-data "skipper.js;." --hidden-import catalog --hidden-import chapters --hidden-import library app.py
```

| 文件 | 作用 |
|---|---|
| [app.py](app.py) | 界面 |
| [core.py](core.py) | 找存档、导出、导入、转移、备份 |
| [catalog.py](catalog.py) | 各运行器和启动器的存档位置表，出了新运行器加一行即可 |
| [library.py](library.py) | 存档库：读存档头（名字、时间、完成度、槽位）、存入、改备注、一键替换 |
| [chapters.py](chapters.py) | 选择章节：下载编辑器组件、调用 Node 沙盒、写入新版本 |
| [tests/test_all.py](tests/test_all.py) | 测试，用合成的假存档，不需要游戏文件：`py -3 -m unittest discover -s tests -v` |
| [skipper.js](skipper.js) | 在 Node 沙盒里调用编辑器组件的桥 |

## 致谢

- [0x000NULL/gta6-save-editor](https://github.com/0x000NULL/gta6-save-editor)（MIT）：选择章节用的存档解密、签名和剧情跳转。
- [XSEmu](https://github.com/zortos293/XSEmu)、[AmericasLauncher](https://github.com/isaac-btw/AmericasLauncher)、
  [ViceLauncher](https://github.com/LuckyHead11/ViceLauncher)、[GTA 6 Save to Anything](https://github.com/Noamb15/gta6-save-to-anything)：
  各运行器的存档位置和格式参考了它们公开的资料和代码（没有复制代码）。

## English

**GTA VI Save Manager** finds the saves of every VIctory / larp-family PC runner (VODKA, LarpCity, Darner, XSEmu, AmericasLauncher,
portable installs…), and lets you export them, import them (this tool's zips, VIctory F1 exports, downloaded saves), move them between
runners (all of these share one container layout, so it is a byte-for-byte copy) and pick a chapter or a story mission.

**Save library**, for players who need more saves than the game's 15 manual slots and one autosave: keep as many saves as you like,
each with a note, the time the game saved it, its load-menu name and completion; search them, and double-click one to put it back
into its slot (as the slot's next version, other slots untouched, current saves backed up first). Library saves are never
overwritten by the game, work with any runner, and are plain zips you can share.
Every write is preceded by an automatic backup, and nothing is written while the game runs.

Chapter select uses [0x000NULL/gta6-save-editor](https://github.com/0x000NULL/gta6-save-editor) (MIT). Its parts contain tables taken
from the game, so they are not shipped here: they are downloaded from the author's site on first use (with your consent) and run in
Node.js 22+ under the permission sandbox, read-only. Skipped missions give no rewards; going back has not been load-tested in game yet;
game build 1.0.2.1 only.

Download the exe from [Releases](../../releases) (Windows 10/11; unsigned, SmartScreen may ask once), or run `py -3 app.py`.

Unofficial; not affiliated with Rockstar Games or Take-Two. No game files, saves or keys are included. MIT licensed, see [LICENSE](LICENSE).
