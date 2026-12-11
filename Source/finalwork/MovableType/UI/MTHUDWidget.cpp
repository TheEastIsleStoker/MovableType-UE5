#include "MovableType/UI/MTHUDWidget.h"
#include "MovableType/Core/MTGameMode.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MovableType/Gameplay/MTTypeBlock.h"
#include "MovableType/Player/MTInteractionComponent.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/TextBlock.h"
#include "Engine/World.h"
#include "Styling/CoreStyle.h"
#include "TimerManager.h"

TSharedRef<SWidget> UMTHUDWidget::RebuildWidget()
{
	if (WidgetTree && WidgetTree->RootWidget == nullptr)
	{
		BuildDefaultWidgetTree();
	}
	return Super::RebuildWidget();
}

void UMTHUDWidget::NativeDestruct()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ToastTimerHandle);
	}
	if (AMTGameMode* OldGM = BoundGameMode.Get())
	{
		OldGM->OnRoomChanged.RemoveDynamic(this, &UMTHUDWidget::HandleRoomChanged);
		OldGM->OnToastMessage.RemoveDynamic(this, &UMTHUDWidget::HandleToastMessage);
	}
	if (UMTInteractionComponent* OldComp = BoundInteractionComp.Get())
	{
		OldComp->OnPromptChanged.RemoveDynamic(this, &UMTHUDWidget::HandlePromptChanged);
		OldComp->OnHeldBlockChanged.RemoveDynamic(this, &UMTHUDWidget::HandleHeldBlockChanged);
		OldComp->OnFocusStateChanged.RemoveDynamic(this, &UMTHUDWidget::HandleFocusStateChanged);
	}
	Super::NativeDestruct();
}

void UMTHUDWidget::BuildDefaultWidgetTree()
{
	UCanvasPanel* RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("HUDRootCanvas"));
	WidgetTree->RootWidget = RootCanvas;

	const FLinearColor InkBg(0.08f, 0.08f, 0.08f, 0.78f);
	const FLinearColor XuanPaper(0.95f, 0.91f, 0.84f, 1.0f);
	const FLinearColor WarmGold(0.86f, 0.70f, 0.36f, 1.0f);

	// 1. Center Crosshair Dot
	CrosshairDot = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("CrosshairDot"));
	CrosshairDot->SetBrushColor(XuanPaper);
	if (UCanvasPanelSlot* CrossSlot = RootCanvas->AddChildToCanvas(CrosshairDot))
	{
		CrossSlot->SetAnchors(FAnchors(0.5f, 0.5f, 0.5f, 0.5f));
		CrossSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		CrossSlot->SetSize(FVector2D(8.0f, 8.0f));
	}

	// 2. Top-Left Room & Held Block Card
	UBorder* StatusCard = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("StatusCard"));
	StatusCard->SetBrushColor(InkBg);
	StatusCard->SetPadding(FMargin(18.0f, 12.0f));
	if (UCanvasPanelSlot* StatusSlot = RootCanvas->AddChildToCanvas(StatusCard))
	{
		StatusSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
		StatusSlot->SetPosition(FVector2D(28.0f, 24.0f));
		StatusSlot->SetAutoSize(true);
	}

	UVerticalBox* StatusVBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("StatusVBox"));
	StatusCard->SetContent(StatusVBox);

	RoomTitleText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("RoomTitleText"));
	RoomTitleText->SetText(MTCharMeta::GetRoomTitle(1));
	RoomTitleText->SetColorAndOpacity(FSlateColor(WarmGold));
	RoomTitleText->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", 18));
	StatusVBox->AddChildToVerticalBox(RoomTitleText);

	HeldBlockText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("HeldBlockText"));
	HeldBlockText->SetText(FText::FromString(TEXT("手持活字：空手")));
	HeldBlockText->SetColorAndOpacity(FSlateColor(XuanPaper));
	HeldBlockText->SetFont(FCoreStyle::GetDefaultFontStyle("Regular", 15));
	if (UVerticalBoxSlot* HeldSlot = StatusVBox->AddChildToVerticalBox(HeldBlockText))
	{
		HeldSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));
	}

	// 3. Center-Bottom Interaction Prompt
	PromptBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("PromptBorder"));
	PromptBorder->SetBrushColor(InkBg);
	PromptBorder->SetPadding(FMargin(22.0f, 10.0f));
	PromptBorder->SetVisibility(ESlateVisibility::Collapsed);
	if (UCanvasPanelSlot* PSlot = RootCanvas->AddChildToCanvas(PromptBorder))
	{
		PSlot->SetAnchors(FAnchors(0.5f, 0.62f, 0.5f, 0.62f));
		PSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		PSlot->SetAutoSize(true);
	}

	PromptText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("PromptText"));
	PromptText->SetColorAndOpacity(FSlateColor(XuanPaper));
	PromptText->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", 17));
	PromptText->SetJustification(ETextJustify::Center);
	PromptBorder->SetContent(PromptText);

	// 4. Top-Center Toast Banner
	ToastBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("ToastBorder"));
	ToastBorder->SetBrushColor(FLinearColor(0.52f, 0.16f, 0.12f, 0.88f));
	ToastBorder->SetPadding(FMargin(24.0f, 10.0f));
	ToastBorder->SetVisibility(ESlateVisibility::Collapsed);
	if (UCanvasPanelSlot* TSlot = RootCanvas->AddChildToCanvas(ToastBorder))
	{
		TSlot->SetAnchors(FAnchors(0.5f, 0.10f, 0.5f, 0.10f));
		TSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		TSlot->SetAutoSize(true);
	}

	ToastText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("ToastText"));
	ToastText->SetColorAndOpacity(FSlateColor(XuanPaper));
	ToastText->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", 16));
	ToastText->SetJustification(ETextJustify::Center);
	ToastBorder->SetContent(ToastText);

	// 5. Bottom-Left Controls Hint
	UBorder* ControlsBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("ControlsBorder"));
	ControlsBorder->SetBrushColor(FLinearColor(0.08f, 0.08f, 0.08f, 0.60f));
	ControlsBorder->SetPadding(FMargin(14.0f, 8.0f));
	if (UCanvasPanelSlot* CSlot = RootCanvas->AddChildToCanvas(ControlsBorder))
	{
		CSlot->SetAnchors(FAnchors(0.0f, 1.0f, 0.0f, 1.0f));
		CSlot->SetAlignment(FVector2D(0.0f, 1.0f));
		CSlot->SetPosition(FVector2D(28.0f, -24.0f));
		CSlot->SetAutoSize(true);
	}

	UTextBlock* ControlsText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("ControlsText"));
	ControlsText->SetText(FText::FromString(TEXT("[WASD] 移动   [空格] 跳跃   [E] 拾取/落印   [G] 重置本室活字   [P/Tab] 菜单")));
	ControlsText->SetColorAndOpacity(FSlateColor(FLinearColor(0.84f, 0.80f, 0.73f, 0.92f)));
	ControlsText->SetFont(FCoreStyle::GetDefaultFontStyle("Regular", 13));
	ControlsBorder->SetContent(ControlsText);
}

void UMTHUDWidget::BindToGameMode(AMTGameMode* GameMode)
{
	if (!IsValid(GameMode) || BoundGameMode.Get() == GameMode)
	{
		return;
	}

	if (AMTGameMode* OldGM = BoundGameMode.Get())
	{
		OldGM->OnRoomChanged.RemoveDynamic(this, &UMTHUDWidget::HandleRoomChanged);
		OldGM->OnToastMessage.RemoveDynamic(this, &UMTHUDWidget::HandleToastMessage);
	}

	BoundGameMode = GameMode;
	GameMode->OnRoomChanged.AddUniqueDynamic(this, &UMTHUDWidget::HandleRoomChanged);
	GameMode->OnToastMessage.AddUniqueDynamic(this, &UMTHUDWidget::HandleToastMessage);
	HandleRoomChanged(GameMode->GetCurrentRoomIndex());
}

void UMTHUDWidget::BindToInteractionComponent(UMTInteractionComponent* InteractionComp)
{
	if (!IsValid(InteractionComp) || BoundInteractionComp.Get() == InteractionComp)
	{
		return;
	}

	if (UMTInteractionComponent* OldComp = BoundInteractionComp.Get())
	{
		OldComp->OnPromptChanged.RemoveDynamic(this, &UMTHUDWidget::HandlePromptChanged);
		OldComp->OnHeldBlockChanged.RemoveDynamic(this, &UMTHUDWidget::HandleHeldBlockChanged);
		OldComp->OnFocusStateChanged.RemoveDynamic(this, &UMTHUDWidget::HandleFocusStateChanged);
	}

	BoundInteractionComp = InteractionComp;
	InteractionComp->OnPromptChanged.AddUniqueDynamic(this, &UMTHUDWidget::HandlePromptChanged);
	InteractionComp->OnHeldBlockChanged.AddUniqueDynamic(this, &UMTHUDWidget::HandleHeldBlockChanged);
	InteractionComp->OnFocusStateChanged.AddUniqueDynamic(this, &UMTHUDWidget::HandleFocusStateChanged);

	HandleHeldBlockChanged(InteractionComp->GetHeldBlock());
	HandleFocusStateChanged(IsValid(InteractionComp->GetFocusedActor()));
	HandlePromptChanged(FText::GetEmpty());
	InteractionComp->RefreshPromptNow();
}

void UMTHUDWidget::HandlePromptChanged(const FText& NewPrompt)
{
	if (!PromptBorder || !PromptText)
	{
		return;
	}

	const bool bHasText = !NewPrompt.IsEmpty();
	PromptBorder->SetVisibility(bHasText ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
	PromptText->SetText(NewPrompt);
}

void UMTHUDWidget::HandleHeldBlockChanged(AMTTypeBlock* NewHeldBlock)
{
	if (!HeldBlockText)
	{
		return;
	}

	if (IsValid(NewHeldBlock))
	{
		const EMTCharType Type = NewHeldBlock->GetCharType();
		HeldBlockText->SetText(FText::FromString(FString::Printf(TEXT("手持活字：%s"), *MTCharMeta::GetTitleString(Type))));
		HeldBlockText->SetColorAndOpacity(FSlateColor(MTCharMeta::GetAccentColor(Type)));
	}
	else
	{
		HeldBlockText->SetText(FText::FromString(TEXT("手持活字：空手")));
		HeldBlockText->SetColorAndOpacity(FSlateColor(FLinearColor(0.95f, 0.91f, 0.84f, 1.0f)));
	}
}

void UMTHUDWidget::HandleFocusStateChanged(bool bHasTarget)
{
	if (CrosshairDot)
	{
		CrosshairDot->SetBrushColor(bHasTarget
			? FLinearColor(0.86f, 0.25f, 0.18f, 1.0f)
			: FLinearColor(0.95f, 0.91f, 0.84f, 0.92f));
	}
}

void UMTHUDWidget::HandleRoomChanged(int32 NewRoomIndex)
{
	if (RoomTitleText)
	{
		RoomTitleText->SetText(MTCharMeta::GetRoomTitle(NewRoomIndex));
	}
}

void UMTHUDWidget::HandleToastMessage(const FText& Message)
{
	if (!ToastBorder || !ToastText)
	{
		return;
	}

	ToastText->SetText(Message);
	ToastBorder->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ToastTimerHandle);
		World->GetTimerManager().SetTimer(ToastTimerHandle, this, &UMTHUDWidget::HideToast, 2.5f, false);
	}
}

void UMTHUDWidget::HideToast()
{
	if (ToastBorder)
	{
		ToastBorder->SetVisibility(ESlateVisibility::Collapsed);
	}
}
