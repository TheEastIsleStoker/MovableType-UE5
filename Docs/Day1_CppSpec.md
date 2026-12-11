# Day 1 C++ Implementation Specification — 《活字·印》(MovableType)

- **Project Path**: `C:\ProgramD\UEProject\finalwork`
- **Engine**: Unreal Engine 5.3.2
- **Module**: `finalwork` (`FINALWORK_API`), modules enabled in `finalwork.Build.cs`: `Core`, `CoreUObject`, `Engine`, `InputCore`, `EnhancedInput`, `UMG`, `Slate`, `SlateCore`, `Niagara`.
- **Target Source Directory**: `Source/finalwork/MovableType/` (do NOT delete or break existing `finalwork*.h/.cpp` template files).

## Critical UE 5.3 C++ Rules
1. Every `UObject*` / `AActor*` / `UActorComponent*` / `UUserWidget*` / `UInputAction*` / `UInputMappingContext*` / `UMaterialInstanceDynamic*` member pointer MUST be marked with `UPROPERTY()` and use `TObjectPtr<T>` in headers.
2. Save all `.h` and `.cpp` files as UTF-8 (without BOM). All Chinese UI strings use `FText::FromString(TEXT("..."))` and `FCoreStyle::GetDefaultFontStyle("Regular", Size)` (or `"Bold"`) so UE's built-in `DroidSansFallback.ttf` renders CJK without missing glyphs.
3. No deprecated UE 5.3 APIs. Keep includes minimal and exact.
4. Provide fallback engine basic shape meshes (`/Engine/BasicShapes/Cube.Cube`, `/Engine/BasicShapes/Cylinder.Cylinder`) via `ConstructorHelpers::FObjectFinder<UStaticMesh>` so every Actor is immediately visible in greybox before Day 2 Blender meshes are imported.

## Required Files & Responsibilities

### 1. `Core/MTGameplayTypes.h`
- `UENUM(BlueprintType) enum class EMTCharType : uint8 { None, Bridge, Lift, Heavy, Seal };`
- `UENUM(BlueprintType) enum class EMTGameFlowState : uint8 { MainMenu, Playing, Paused, Victory };`
- Inline helper struct `FMTCharMeta` with static helpers:
  - `GetGlyphString(EMTCharType)` -> `桥`, `升`, `重`, `印`
  - `GetTitleText(EMTCharType)` -> `【桥】横跨断水`, `【升】托举登高`, `【重】镇石启门`, `【印】排版成篇`
  - `GetAccentColor(EMTCharType)` -> distinct ink/vermilion/jade/gold `FLinearColor`
  - `GetRoomTitle(int32 RoomIndex)` -> `第一室 · 初印成桥`, `第二室 · 拆字登阁`, `第三室 · 排版成篇`

### 2. `Core/IMTInteractable.h`
- `UINTERFACE(MinimalAPI, Blueprintable) class UMTInteractable : public UInterface`
- `class FINALWORK_API IMTInteractable`:
  - `CanInteract(AActor* Interactor) const`
  - `GetInteractPrompt(AActor* Interactor) const`
  - `OnInteract(AActor* Interactor)`
  - `SetHighlighted(bool bHighlight)`
  All `BlueprintNativeEvent, BlueprintCallable`.

### 3. `Gameplay/MTMechanismBase.h/.cpp`
- Abstract `AActor` (`AMTMechanismBase`):
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) EMTCharType RequiredCharType = EMTCharType::None;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) float TransitionDuration = 0.8f;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UNiagaraSystem> ActivateVFX;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> ActivateSound;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> DeactivateSound;`
  - `SetActivated(bool bNewActive, EMTCharType SourceChar)`: checks `RequiredCharType == EMTCharType::None || RequiredCharType == SourceChar` when activating; always allows deactivating. Triggers VFX/Sound on state change and enables Tick until `TransitionAlpha` reaches target (`1.f` or `0.f`).
  - Virtual `UpdateTransition(float Alpha)` overridden by subclasses.
  - `UFUNCTION(BlueprintImplementableEvent) void BP_OnActivationChanged(bool bActive);`

### 4. `Gameplay/MTMechanisms.h/.cpp`
- **`AMTBridgeMechanism : public AMTMechanismBase`**:
  - Defaults `RequiredCharType = EMTCharType::Bridge`.
  - Root `USceneComponent`, child `UStaticMeshComponent* BridgeMesh` (default Cube, relative scale `FVector(4.5f, 2.0f, 0.25f)`).
  - Creates `UMaterialInstanceDynamic` in `BeginPlay` if material exists; sets scalar parameter `DissolveAmount` (`Alpha`).
  - Smoothly scales Z (`FMath::Lerp(0.02f, InitialBridgeScale.Z, Alpha)`) and toggles `SetVisibility(Alpha > 0.02f)` and `SetCollisionEnabled(Alpha >= 0.35f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision)`.
  - Starts deactivated at `Alpha = 0.f`.
- **`AMTLiftMechanism : public AMTMechanismBase`**:
  - Defaults `RequiredCharType = EMTCharType::Lift`, `TransitionDuration = 1.6f`.
  - Root `USceneComponent`, child `UStaticMeshComponent* PlatformMesh` (default Cube, scale `FVector(2.2f, 2.2f, 0.25f)`).
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector ActiveRelativeOffset = FVector(0.f, 0.f, 340.f);`
  - `UpdateTransition(float Alpha)` moves `PlatformMesh` with `FMath::InterpEaseInOut(StartRelativeLoc, StartRelativeLoc + ActiveRelativeOffset, Alpha, 2.0f)`.
- **`AMTHeavyGateMechanism : public AMTMechanismBase`**:
  - Defaults `RequiredCharType = EMTCharType::Heavy`, `TransitionDuration = 1.1f`.
  - Root `USceneComponent`, children:
    - `UStaticMeshComponent* PressurePadMesh` (Cube scale `1.4, 1.4, 0.15`)
    - `UStaticMeshComponent* HeavyWeightMesh` (Cube scale `0.9, 0.9, 0.9`, starts hidden above pad)
    - `UStaticMeshComponent* GateMesh` (Cube scale `0.4, 3.2, 3.6`, positioned at `GateClosedOffset`)
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector WeightDropStartOffset = FVector(0.f, 0.f, 220.f);`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector WeightRestOffset = FVector(0.f, 0.f, 55.f);`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector GateOpenOffset = FVector(0.f, 0.f, 380.f);`
  - `UpdateTransition(float Alpha)`: first half (`0..0.45`) manifests and drops `HeavyWeightMesh` onto pad; second half (`0.35..1.0`) smoothly slides `GateMesh` from its initial relative location to `Initial + GateOpenOffset`.

### 5. `Gameplay/MTTypeBlock.h/.cpp`
- Implements `IMTInteractable`.
- `UPROPERTY(EditAnywhere, BlueprintReadWrite) EMTCharType CharType = EMTCharType::Bridge;`
- `UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 RoomIndex = 1;`
- `UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> BlockMesh;` (default Cube scale `0.42, 0.42, 0.26`)
- `UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UTextRenderComponent> GlyphText;` (placed on top face, centered, rotated flat facing +Z, showing Chinese glyph character so it is immediately readable in whitebox).
- `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UTexture2D> CustomGlyphTexture;`
- `UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly) TObjectPtr<AMTPrintSlot> SlottedIn;`
- `UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly) bool bIsHeld = false;`
- Stores `FTransform HomeTransform` in `BeginPlay`.
- `RefreshVisuals()` updates `GlyphText` string/color and dynamic material params (`GlyphTexture`, `AccentColor`, `HighlightIntensity`).
- `SetHeldState(bool bNewHeld)`: toggles collision (`NoCollision` when held, `QueryAndPhysics` when placed in world).
- `SetSlottedState(bool bSlotted, AMTPrintSlot* InSlot)`: updates `SlottedIn`, keeps `QueryOnly` collision when slotted so player can still look at it or the slot.
- `ResetToHome()`: if slotted, notifies slot to clear; if held, notifies player interaction component to drop; detaches and restores `HomeTransform` & collision.
- `OnInteract(AActor* Interactor)`: if slotted, forwards to `SlottedIn->OnInteract(Interactor)`; otherwise asks player's `UMTInteractionComponent` to pick up this block (if empty-handed).

### 6. `Gameplay/MTPrintSlot.h/.cpp`
- Implements `IMTInteractable`.
- `DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FMTOnPrintSlotChanged, AMTPrintSlot*, Slot, AMTTypeBlock*, Block, bool, bPlaced);`
- Components:
  - `UStaticMeshComponent* DeskMesh` (default Cube scale `1.0, 1.0, 0.9`)
  - `UStaticMeshComponent* PaperMesh` (default Cube scale `0.78, 0.78, 0.04` on top of desk)
  - `USceneComponent* BlockSnapPoint` (just above PaperMesh)
  - `UTextRenderComponent* SlotHintText` (optional readable label, e.g. `印台` or `印台·重`)
- Properties:
  - `UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<AMTMechanismBase>> LinkedMechanisms;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<EMTCharType> AllowedCharTypes;` (empty = accepts any)
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) FText SlotDisplayName;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UNiagaraSystem> StampVFX;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> StampSound;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> RemoveSound;`
  - `UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly) TObjectPtr<AMTTypeBlock> CurrentBlock;`
  - `UPROPERTY(BlueprintAssignable) FMTOnPrintSlotChanged OnSlotChanged;`
- Methods:
  - `CanAcceptChar(EMTCharType CharType) const`
  - `ClearSlot(bool bNotifyMechanisms = true)`
  - `OnInteract(AActor* Interactor)`:
    1. Empty slot + Player holding block: check `CanAcceptChar`; if rejected, push toast via `AMTGameMode::BroadcastToast(...)` and return; else snap block into `BlockSnapPoint`, play VFX/Sound, activate linked mechanisms, broadcast `OnSlotChanged(this, Block, true)`.
    2. Occupied slot + Player empty-handed: remove `CurrentBlock`, give to player, deactivate linked mechanisms, play `RemoveSound`, broadcast `OnSlotChanged(this, Removed, false)`.
    3. Occupied slot + Player holding another block: if `CanAcceptChar(HeldBlock->CharType)`, swap smoothly (deactivate old mechanisms, return old block to player, place new block, activate new mechanisms, broadcast both transitions cleanly).

### 7. `Gameplay/MTFinalAltar.h/.cpp`
- `AActor`:
  - `UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> AltarMesh;`
  - `UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<AMTPrintSlot>> RequiredSlots;`
  - `UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<AActor>> VictoryVisualActors;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UNiagaraSystem> VictoryVFX;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> VictorySound;`
  - In `BeginPlay`, subscribes `HandleSlotChanged` to every valid slot in `RequiredSlots`.
  - When all `RequiredSlots` are non-empty and `CurrentBlock != nullptr`, fires once (`bVictoryTriggered = true`), spawns VFX/Sound, and calls `AMTGameMode::TriggerVictory()`.

### 8. `Gameplay/MTRoomZone.h/.cpp`
- `AActor`:
  - `UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UBoxComponent> ZoneBox;`
  - `UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> RespawnPoint;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 RoomIndex = 1;`
  - `UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bIsKillZone = false;`
  - `OnComponentBeginOverlap`:
    - If `bIsKillZone`: `AMTTypeBlock` -> `ResetToHome()` + toast `"活字已自动归位"`; `AMTCharacter` -> `GameMode->RespawnPlayer()` + toast `"跌落水池，已回到本室起点"`.
    - Else: `AMTCharacter` -> `GameMode->SetCurrentRoom(RoomIndex, RespawnPoint->GetComponentTransform())`.

### 9. `Player/MTInteractionComponent.h/.cpp` & `Player/MTCharacter.h/.cpp`
- `UMTInteractionComponent`:
  - `TraceDistance = 360.f`, `InteractCooldown = 0.15f`.
  - `TickComponent`: traces from owning character's `FirstPersonCamera`, updates `FocusedActor` + `SetHighlighted`, smoothly interpolates `HeldBlock` to character's `HoldPoint` transform.
  - `TryInteract()`: enforces cooldown, calls `IMTInteractable::Execute_OnInteract` on focused actor.
  - `HoldBlock(AMTTypeBlock* Block)` / `ReleaseHeldBlock()` / `GetHeldBlock()`.
  - Delegates: `OnPromptChanged(FText)`, `OnHeldBlockChanged(AMTTypeBlock*)`, `OnFocusStateChanged(bool bHasTarget)`.
- `AMTCharacter : public ACharacter`:
  - `UCameraComponent* FirstPersonCamera` (relative `(0, 0, 64)`, `bUsePawnControlRotation = true`).
  - `USceneComponent* HoldPoint` attached to `FirstPersonCamera` at `(62.f, 26.f, -20.f)`.
  - `UMTInteractionComponent* InteractionComponent`.
  - Enhanced Input properties (`DefaultMappingContext`, `MoveAction`, `LookAction`, `JumpAction`, `InteractAction`, `ResetRoomAction`, `PauseAction`) with **automatic runtime fallback construction** (`EnsureRuntimeInputAssets()`) so WASD, Mouse Look, Space, E, G, P/Tab/Escape work immediately with zero manual asset wiring! Note: map `P` and `Tab` as pause/menu keys alongside `Escape` (since PIE captures `Escape` to exit PIE in Editor!).

### 10. `Core/MTGameMode.h/.cpp` & `Core/MTPlayerController.h/.cpp`
- `AMTGameMode : public AGameModeBase`:
  - Defaults `DefaultPawnClass = AMTCharacter::StaticClass()`, `PlayerControllerClass = AMTPlayerController::StaticClass()`.
  - `FlowState` starts at `EMTGameFlowState::MainMenu` (with a `UPROPERTY(EditAnywhere) bool bStartInMainMenu = true;` so editor testing can toggle if needed).
  - Tracks `CurrentRoomIndex = 1`, `CurrentRespawnTransform`, `ElapsedPlaySeconds` (ticks only while `FlowState == Playing`).
  - `StartGame()`, `TogglePause()`, `RestartGame()`, `TriggerVictory()`, `ResetCurrentRoomBlocks()`, `RespawnPlayer()`, `SetCurrentRoom(int32, const FTransform&)`, `BroadcastToast(const FText&)`.
  - Multicast delegates for UI updates (`OnFlowStateChanged`, `OnRoomChanged`, `OnToastMessage`).
- `AMTPlayerController : public APlayerController`:
  - `UPROPERTY(EditDefaultsOnly) TSubclassOf<UMTHUDWidget> HUDWidgetClass;` (defaults to `UMTHUDWidget::StaticClass()`)
  - `UPROPERTY(EditDefaultsOnly) TSubclassOf<UMTMenuWidget> MenuWidgetClass;` (defaults to `UMTMenuWidget::StaticClass()`)
  - Creates both widgets in `BeginPlay`, binds to `AMTGameMode` and `UMTInteractionComponent`, manages `FInputModeUIOnly` / `FInputModeGameOnly`, `bShowMouseCursor`, and `SetPause`.

### 11. `UI/MTHUDWidget.h/.cpp` & `UI/MTMenuWidget.h/.cpp`
- Both build their complete UMG widget hierarchy programmatically in `RebuildWidget()` (if `WidgetTree->RootWidget == nullptr`) using `UCanvasPanel`, `UBorder`, `UVerticalBox`, `UHorizontalBox`, `UTextBlock`, `UButton`, and `FCoreStyle::GetDefaultFontStyle` so Chinese text renders crisply out of the box without needing manual WBP authoring on Day 1!
- Aesthetic palette: Xuan paper cream (`#F4ECE0`), ink charcoal (`#1C1B1A` @ 82% alpha), vermilion red accent (`#B83B2A`), warm gold (`#D4A857`).
- `UMTHUDWidget`:
  - Center crosshair dot (white normally, vermilion `#D94632` when focused on interactable).
  - Center-bottom interaction prompt pill.
  - Top-left room name + held block card (`当前手持：【桥】横跨断水` or `当前空手`).
  - Top-center toast banner with auto-hide timer (2.5s).
  - Bottom-left key hints (`[WASD] 移动  [空格] 跳跃  [E] 拾取/落印  [G] 重置本室  [P] 菜单`).
- `UMTMenuWidget`:
  - `MainMenu` panel: Title `活 字 · 印`, subtitle `北宋毕昇活字印刷意象 3D 解谜`, concise rules, `开始体验` button, `退出` button.
  - `Paused` panel: `继续游戏`, `重置当前室活字`, `重新开始`, `退出`.
  - `Victory` panel: `排版成篇 · 印成`, formatted elapsed time, short cultural tribute on Bi Sheng's movable type, `再玩一次`, `退出`.
