# 《活字·印》（MovableType）团队分工与贡献说明文档

- **项目名称**：《活字·印》（MovableType）— 基于中国古代活字印刷术的 UE 5.3.2 3D 解谜游戏
- **小组成员**：唐梅盛、矣润羲、何知怡、黄沛思（共 4 人）
- **开发周期**：3 天冲刺开发（含 UE 5.3.2 C++ 核心系统、10 个高精度新中式 3D 资产、5 室完整关卡与 Windows `Shipping` 独立打包）
- **代码仓库**：https://github.com/TheEastIsleStoker/MovableType-UE5

> **分工设计原则**：结合 UE 课程考核要求，确保**每位成员均深度参与 UE 5.3.2 引擎内开发工作**（涵盖 C++ 核心架构、机关组件与碰撞管线、关卡/材质图/Niagara/Lumen、UMG/Slate 界面与音频纹理系统），同时按模块技术复杂度合理分配难度与工作量占比。

---

## 一、成员分工与 UE 核心职责总览

| 成员 | 担任角色 | 难度评级 | 工作量占比 | UE 5.3.2 引擎内核心职责摘要 |
| :--- | :--- | :---: | :---: | :--- |
| **唐梅盛** | **组长 / UE 核心架构主程** | ★★★★★ | **35%** | UE C++ 核心框架（GameMode/PlayerController/UInterface）、零配置 Enhanced Input、射线交互与印台/总坛状态机、防软锁系统、UBT 编译与 Windows `Shipping` 烹饪打包 |
| **矣润羲** | **UE 机关组件与 3D 资产管线负责人** | ★★★★☆ | **25%** | UE 三大机关子类 C++ 实现（`MTMechanismBase` 体系、多槽位 MID 动态溶解与载人位移）、10 个新中式精雕资产制作与 UE FBX 厘米级入库、`UBodySetup` 碰撞体与多材质槽位配置 |
| **何知怡** | **UE 关卡、材质着色器与光影特效负责人** | ★★★★☆ | **22%** | UE 5 室单图关卡搭建与机关引用装配、UE Material Graph 自定义着色器（水墨溶解/世界对齐砖石/动态水波墨池）、Niagara 粒子系统与 Lumen 光影/后处理调优 |
| **黄沛思** | **UE UI（UMG/Slate）、音频与测试交付负责人** | ★★★☆☆ | **18%** | UE UMG/Slate 中文界面 C++ 实现（HUD/菜单/世界空间 `WidgetComponent`）、UE `SoundWave`/`AmbientSound` 音频集成与纹理压缩配置、PIE/成品包回归测试与项目答辩文档 |

---

## 二、各成员具体工作明细与交付成果

### 1. 唐梅盛（组长 / UE 核心架构、交互系统与打包联调 — 35%）
负责技术难度最高的 UE 5.3.2 底层游戏框架、输入交互体系、核心玩法闭环与最终发布打包：

- **UE C++ 核心框架与状态流转（`Source/finalwork/MovableType/Core/`）**
  - 实现 `MTGameplayTypes.h`（`EMTCharType`、`EMTGameFlowState` 反射枚举与 5 室元数据）、`IMTInteractable.h`（UE `UInterface` 统一交互契约）。
  - 实现 `AMTGameMode` 与 `AMTPlayerController`：统筹主界面/游玩/暂停/通关状态机、计时统计、多房间进度切换、防软锁一键归位（`ResetCurrentRoomBlocks`）及 `FInputModeGameOnly` / `FInputModeGameAndUI` 输入焦点无缝切换。
- **UE Enhanced Input 与第一人称交互组件（`Source/finalwork/MovableType/Player/`）**
  - 实现 `AMTCharacter` 与 `UMTInteractionComponent`：采用运行时动态构造 `UInputAction` + `UInputMappingContext` 方案，无需手动配置输入资产即可支持 WASD/鼠标视角/跳跃/`E` 交互/`G` 重置/`Esc·P·Tab` 暂停（含 `bTriggerWhenPaused` 暂停态唤醒）。
  - 实现基于 `LineTraceSingleByChannel` 的实时准星聚焦与高亮、0.15s 交互防重入冷却、`HoldPoint` 平滑插值吸附及手持活字呼吸微晃效果。
- **UE 印台、排版总坛与防卡关区域逻辑（`Source/finalwork/MovableType/Gameplay/`）**
  - 实现 `AMTPrintSlot`：空台落印、空手取字、持字直接替换三态闭环，内置 `0.16s` 盖章下压 `Tick` 动画与 `FMTOnPrintSlotChanged` 动态多播委托。
  - 实现 `AMTFinalAltar`（多槽位完成度监听与终局事件广播）与 `AMTRoomZone`（`UBoxComponent` 重叠事件驱动房间存档点更新与墨池跌落自动归位）。
- **UE 工程构建、跨模型 Code Review 与 Shipping 打包**
  - 维护 `finalwork.Build.cs`（接入 `EnhancedInput`/`UMG`/`Slate`/`Niagara`）与 `Config/DefaultEngine.ini`、`Config/DefaultGame.ini` 精准烹饪白名单；修复 GC 指针与头文件依赖问题；通过 UBT 与 `RunUAT BuildCookRun` 输出可独立运行的 Windows `Shipping` 成品包（`Build/Windows/finalwork.exe`，325.4 MB）。

---

### 2. 矣润羲（UE 机关组件开发与 3D 资产/碰撞管线 — 25%）
负责 UE 场景机关的 C++ 行为实现，以及全部 10 个宋代精雕模型从建模到 UE 引擎入库、碰撞与材质槽位对接：

- **UE 机关基类与三大动态机关 C++ 实现（`MTMechanismBase` / `MTMechanisms` / `MTTypeBlock`）**
  - 编写 `AMTMechanismBase` 抽象基类（统一管理 `TransitionAlpha` 平滑过渡、`RequiredCharType` 校验、Niagara 特效与音效触发）。
  - 实现三大具体机关类：
    - `AMTBridgeMechanism`：为木桥所有材质槽位创建 `UMaterialInstanceDynamic`（`BridgeMIDs`），同步驱动 `DissolveAmount` 水墨溶解参数并按阈值动态切换 `ECollisionEnabled::QueryAndPhysics`；
    - `AMTLiftMechanism`：基于 `FMath::InterpEaseInOut` 实现平稳无抖动的载人青石升降台；
    - `AMTHeavyGateMechanism`：实现“玉玺镇石多槽溶解下落 → 朱漆宫门平滑抬升开启”的两段式联动。
  - 配合完成 `AMTTypeBlock` 静态网格组件、`SetRenderCustomDepth` 悬停高亮与动态材质参数对接。
- **UE 静态网格资产管线与碰撞物理配置（`Content/MovableType/Meshes/`）**
  - 建立 Blender→UE 1:1 厘米尺度导出标准，通过 `AssetImportTask` 批量导入全部 10 个新中式精雕资产并完成边界框校验：
    - P0 印章：`SM_TypeBlock`（4,932 面，顶面独立 0..1 平面 UV + 铜饰第 3 槽位）、`SM_HeavyWeight`（12,704 面，蟠龙瑞兽钮玉玺）；
    - P1 交互台：`SM_PrintSlot`（16,328 面，明宋风宣纸印案）、`SM_FinalAltar`（14,996 面，须弥座排版总坛）；
    - P2 机关：`SM_WoodBridge`（16,108 面，宋代木虹桥）、`SM_LiftPlatform`（青石八卦升降台）、`SM_StoneGate`（16,560 面，朱漆门钉宫门）；
    - P3 建筑氛围：`SM_ArchRoof`（18,792 面，歇山飞檐斗拱顶）、`SM_ChineseLantern`（雕花六角宫灯柱）、`SM_TypeRack`（17,518 面，宋代活字检字木架）。
  - 配置 UE `UBodySetup` 物理碰撞，针对拱桥、印案、升降台与总坛启用 `CTF_USE_COMPLEX_AS_SIMPLE` 精确碰撞，确保玩家跨越拱桥与操作印台顺滑无卡脚（源文件见 `ArtAssets/FBX/`、`Docs/SculptScripts/`）。

---

### 3. 何知怡（UE 关卡构建、Material Graph 着色器与 Niagara/Lumen 渲染 — 22%）
负责 UE 引擎内的关卡策划与装配、核心材质节点网络编写、粒子特效和全局光影后处理：

- **UE 5 室递进解谜关卡设计与装配（`Content/MovableType/Maps/L_MovableType.umap`）**
  - 策划并搭建单图连通式 5 室宋代活字书院关卡（编写 UE Editor Python 自动化构建脚本 `Docs/build_day1_greybox.py`、`Docs/ue_build_5rooms.py`），完成全部 `AMTPrintSlot -> LinkedMechanisms` 与 `AMTFinalAltar -> RequiredSlots` 实例引用绑定、`PlayerStart` 构图及水池 KillZone 布设：
    1. **第一室 · 初印成桥**：教学落印建桥过墨池；
    2. **第二室 · 登阁飞虹**：升降台与二层高空飞桥立体探索；
    3. **第三室 · 镇石启阁**：玉玺镇石启宫门、入藏经偏厅取「桥」跨池；
    4. **第四室 · 连环拆印**：同室串联「桥 → 升 → 重」三大机关，高廊镇印远距离开启下层主殿宫门；
    5. **第五室 · 排版成篇**：三槽御制总坛（「桥 / 印 / 重」），先启阁登台集字再拆回「重」字完成 `3/3` 排版通关。
- **UE Material Graph 自定义着色器开发（`Content/MovableType/Materials/`）**
  - 构建核心视觉材质 `M_MT_InkDissolve`（`BLEND_MASKED` + 世界空间 3D `Noise` + `Abs`/`OneMinus` 发光边缘带，输出朱砂/鎏金水墨凝结特效）；
  - 构建世界坐标对齐（`WorldPosition` 投影）的青石板地砖 `M_MT_StoneFloor` 与古灰砖墙 `M_MT_CourtyardWall`（彻底消除大面积拉伸）；
  - 构建双层 `Panner` 交错滚动波纹法线的动态反光墨池材质 `M_MT_InkWater`；
  - 构建阳刻自发光材质 `M_MT_GlyphFace`、宣纸墨晕材质 `M_MT_XuanPaperTex`、终局发光卷轴材质 `M_MT_VictoryScroll` 及配套 `MaterialInstanceConstant`。
- **UE Niagara 特效与 Lumen 光影后处理**
  - 配置落印爆散粒子 `NS_StampBurst`、终局礼赞粒子 `NS_VictoryBurst` 及五室漂浮金尘粒子；
  - 搭建并调优暖黄昏 `DirectionalLight`、`SkyLight`、`SkyAtmosphere`、`ExponentialHeightFog`、宫灯 `PointLight` 及全局无界 `PostProcessVolume`（Bloom、Vignette、曝光区间控制）。

---

### 4. 黄沛思（UE UMG/Slate 界面开发、音频/纹理集成与测试交付 — 18%）
负责 UE 引擎内的中文 UI 界面编程、音频系统与纹理资源集成、实机回归测试以及交付文档整理：

- **UE UMG / Slate 界面 C++ 开发（`Source/finalwork/MovableType/UI/`）**
  - 通过 `RebuildWidget()` 与 `WidgetTree` 纯 C++ 动态构建整套新中式（宣纸白/墨黑/朱砂/鎏金）UI，采用 `FCoreStyle::GetDefaultFontStyle` 调用 UE 内置 CJK 回退字体实现零乱码中文渲染：
    - `UMTHUDWidget`：订阅 `AMTGameMode` 与 `UMTInteractionComponent` 委托，实时驱动变色准星、交互提示条、左上角室名与手持活字状态卡、顶部 `FTimerHandle` 自动消退 Toast 与底部按键指引；
    - `UMTMenuWidget`：实现主菜单、暂停菜单（含一键重置本室/重新开始）与通关结算界面（展示精确通关用时及《梦溪笔谈》毕昇活字印刷文化结语）；
    - `UMTWorldLabelWidget`：配合 UE `UWidgetComponent` 构建世界空间中文印台铭牌。
- **UE 音频系统集成与纹理资产配置（`Content/MovableType/Audio/`、`Content/MovableType/Textures/`）**
  - 制作并导入 6 条五声音阶古风 `SoundWave`（落印木击、取字木声、水墨机关、镇石石门、古筝通关琶音与 16 秒循环庭院 BGM），在关卡中配置 `AmbientSound`（`MT_CourtyardBGM`）与 `UAudioComponent` 音量平衡，并将所有音效完整挂载到 `AMTTypeBlock`、`AMTPrintSlot`、`AMTMechanismBase` 与 `AMTFinalAltar`。
  - 制作 1024px 隶书阳刻木活字贴图与发光遮罩（`桥/升/重/印`）、朱丝栏宣纸底纹、终局卷轴、五室入口书法牌匾及地砖/墙面/水波无缝法线图，并在 UE 内完成法线贴图 `TC_NORMALMAP` 与非 `sRGB` 压缩规范配置（脚本见 `Docs/ue_day2_fx_audio_polish.py`）。
- **UE 实机 QA 验收与课程提交文档**
  - 在 UE PIE 编辑器与 Windows `Shipping` 独立包下完成 5 室全流程通关测试与边界回归（墨池跌落归位、跨室持字重置、快速连按防重入、多分辨率 UI 适配）；
  - 撰写并维护项目首页 `README.md`、答辩 2 分钟实机演示脚本 `Docs/FinalReport_Submission.md` 及本分工文档 `Docs/Team_Division.md`。

---

## 三、协作开发里程碑记录

| 阶段 | 主要 UE 协同内容 | 关键里程碑产出 |
| :--- | :--- | :--- |
| **Day 1** | 唐梅盛搭建 UE C++ 核心框架、Enhanced Input 与印台交互；矣润羲实现三大机关基类与白盒碰撞；何知怡搭建初版关卡白盒；黄沛思落地中文 UMG HUD/菜单 | 0 错误通过 UBT 编译，UE PIE 跑通「取字→落印→生机关→取字收回」完整闭环 |
| **Day 2** | 矣润羲导入初版新中式资产并调优多槽动态材质；何知怡编写水墨溶解着色器与 Lumen/Niagara 氛围；黄沛思完成书法贴图、UE 纹理配置与五声音阶音频挂载 | 全场景去白盒化，视听反馈完整联动 |
| **Day 3** | 矣润羲完成 10 个万面级精雕资产 UE 入库与 `ComplexAsSimple` 碰撞校验；何知怡扩建 5 室完整书院及世界对齐砖石/动态水波材质；唐梅盛打磨盖章手感并完成 `Shipping` 打包；黄沛思完成全流程测试、文档整理与 GitHub 归档 | 产出 325.4 MB Windows `Shipping` 独立可执行包 `finalwork.exe` 并完成 GitHub 推送 |
