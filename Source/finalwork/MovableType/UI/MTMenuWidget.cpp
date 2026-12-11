#include "MovableType/UI/MTMenuWidget.h"
#include "MovableType/Core/MTGameMode.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/TextBlock.h"
#include "Components/Button.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Styling/CoreStyle.h"

TSharedRef<SWidget> UMTMenuWidget::RebuildWidget()
{
	if (WidgetTree && WidgetTree->RootWidget == nullptr)
	{
		BuildDefaultWidgetTree();
	}
	return Super::RebuildWidget();
}

UButton* UMTMenuWidget::CreateStyledButton(const FName& Name, const FString& Label, const FLinearColor& BgColor, UTextBlock*& OutLabel)
{
	UButton* Btn = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
	Btn->SetBackgroundColor(BgColor);

	OutLabel = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), FName(*(Name.ToString() + TEXT("_Label"))));
	OutLabel->SetText(FText::FromString(Label));
	OutLabel->SetColorAndOpacity(FSlateColor(FLinearColor(0.96f, 0.93f, 0.87f, 1.0f)));
	OutLabel->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", 17));
	OutLabel->SetJustification(ETextJustify::Center);

	Btn->SetContent(OutLabel);
	return Btn;
}

void UMTMenuWidget::BuildDefaultWidgetTree()
{
	UCanvasPanel* RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("MenuRootCanvas"));
	WidgetTree->RootWidget = RootCanvas;

	// Full-screen translucent ink backdrop
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("MenuBackdrop"));
	Backdrop->SetBrushColor(FLinearColor(0.05f, 0.05f, 0.05f, 0.68f));
	Backdrop->SetHorizontalAlignment(HAlign_Center);
	Backdrop->SetVerticalAlignment(VAlign_Center);
	if (UCanvasPanelSlot* BackSlot = RootCanvas->AddChildToCanvas(Backdrop))
	{
		BackSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BackSlot->SetOffsets(FMargin(0.0f));
	}

	// Center Card
	UBorder* Card = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("MenuCard"));
	Card->SetBrushColor(FLinearColor(0.11f, 0.10f, 0.09f, 0.94f));
	Card->SetPadding(FMargin(48.0f, 36.0f));
	Backdrop->SetContent(Card);

	UVerticalBox* VBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("MenuVBox"));
	Card->SetContent(VBox);

	TitleText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("TitleText"));
	TitleText->SetText(FText::FromString(TEXT("活  字  ·  印")));
	TitleText->SetColorAndOpacity(FSlateColor(FLinearColor(0.96f, 0.91f, 0.83f, 1.0f)));
	TitleText->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", 36));
	TitleText->SetJustification(ETextJustify::Center);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(TitleText))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));
	}

	SubtitleText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("SubtitleText"));
	SubtitleText->SetText(FText::FromString(TEXT("北宋庆历 · 毕昇活字印刷意象 3D 解谜")));
	SubtitleText->SetColorAndOpacity(FSlateColor(FLinearColor(0.85f, 0.66f, 0.34f, 1.0f)));
	SubtitleText->SetFont(FCoreStyle::GetDefaultFontStyle("Regular", 15));
	SubtitleText->SetJustification(ETextJustify::Center);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(SubtitleText))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 20.0f));
	}

	BodyText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("BodyText"));
	BodyText->SetColorAndOpacity(FSlateColor(FLinearColor(0.86f, 0.82f, 0.76f, 1.0f)));
	BodyText->SetFont(FCoreStyle::GetDefaultFontStyle("Regular", 14));
	BodyText->SetJustification(ETextJustify::Center);
	BodyText->SetAutoWrapText(true);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(BodyText))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 26.0f));
	}

	const FLinearColor Vermilion(0.72f, 0.21f, 0.16f, 1.0f);
	const FLinearColor SlateDark(0.24f, 0.23f, 0.21f, 1.0f);

	UTextBlock* PrimaryLabelRaw = nullptr;
	PrimaryButton = CreateStyledButton(TEXT("PrimaryButton"), TEXT("开始体验"), Vermilion, PrimaryLabelRaw);
	PrimaryButtonLabel = PrimaryLabelRaw;
	PrimaryButton->OnClicked.AddDynamic(this, &UMTMenuWidget::HandlePrimaryClicked);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(PrimaryButton))
	{
		S->SetHorizontalAlignment(HAlign_Fill);
		S->SetPadding(FMargin(24.0f, 6.0f));
	}

	UTextBlock* UnusedLabel = nullptr;
	ResetRoomButton = CreateStyledButton(TEXT("ResetRoomButton"), TEXT("重置当前室活字 (G)"), SlateDark, UnusedLabel);
	ResetRoomButton->OnClicked.AddDynamic(this, &UMTMenuWidget::HandleResetRoomClicked);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(ResetRoomButton))
	{
		S->SetHorizontalAlignment(HAlign_Fill);
		S->SetPadding(FMargin(24.0f, 6.0f));
	}

	RestartButton = CreateStyledButton(TEXT("RestartButton"), TEXT("重新开始"), SlateDark, UnusedLabel);
	RestartButton->OnClicked.AddDynamic(this, &UMTMenuWidget::HandleRestartClicked);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(RestartButton))
	{
		S->SetHorizontalAlignment(HAlign_Fill);
		S->SetPadding(FMargin(24.0f, 6.0f));
	}

	QuitButton = CreateStyledButton(TEXT("QuitButton"), TEXT("退出游戏"), SlateDark, UnusedLabel);
	QuitButton->OnClicked.AddDynamic(this, &UMTMenuWidget::HandleQuitClicked);
	if (UVerticalBoxSlot* S = VBox->AddChildToVerticalBox(QuitButton))
	{
		S->SetHorizontalAlignment(HAlign_Fill);
		S->SetPadding(FMargin(24.0f, 6.0f));
	}
}

void UMTMenuWidget::BindToGameMode(AMTGameMode* GameMode)
{
	BoundGameMode = GameMode;
}

void UMTMenuWidget::ApplyFlowState(EMTGameFlowState NewState)
{
	CurrentState = NewState;

	if (NewState == EMTGameFlowState::Playing)
	{
		SetVisibility(ESlateVisibility::Collapsed);
		return;
	}

	SetVisibility(ESlateVisibility::Visible);

	if (!TitleText || !SubtitleText || !BodyText || !PrimaryButton || !PrimaryButtonLabel || !ResetRoomButton || !RestartButton)
	{
		return;
	}

	if (NewState == EMTGameFlowState::MainMenu)
	{
		TitleText->SetText(FText::FromString(TEXT("活  字  ·  印")));
		SubtitleText->SetText(FText::FromString(TEXT("北宋庆历 · 毕昇活字印刷意象 3D 解谜")));
		BodyText->SetText(FText::FromString(TEXT("拾取木活字，嵌入宣纸印台，落印即可化字为机。\n取走活字则机关收回，善用拆字与排版，点亮总坛即可通关。")));
		PrimaryButtonLabel->SetText(FText::FromString(TEXT("开始体验")));
		PrimaryButton->SetVisibility(ESlateVisibility::Visible);
		ResetRoomButton->SetVisibility(ESlateVisibility::Collapsed);
		RestartButton->SetVisibility(ESlateVisibility::Collapsed);
	}
	else if (NewState == EMTGameFlowState::Paused)
	{
		TitleText->SetText(FText::FromString(TEXT("暂  停")));
		SubtitleText->SetText(FText::FromString(TEXT("按 P / Tab 可快速返回")));
		BodyText->SetText(FText::FromString(TEXT("若活字放错或掉入水池，可随时重置当前室活字。")));
		PrimaryButtonLabel->SetText(FText::FromString(TEXT("继续游戏")));
		PrimaryButton->SetVisibility(ESlateVisibility::Visible);
		ResetRoomButton->SetVisibility(ESlateVisibility::Visible);
		RestartButton->SetVisibility(ESlateVisibility::Visible);
	}
	else if (NewState == EMTGameFlowState::Victory)
	{
		const int32 TotalSeconds = BoundGameMode.IsValid() ? FMath::RoundToInt(BoundGameMode->GetElapsedPlaySeconds()) : 0;
		const int32 Minutes = TotalSeconds / 60;
		const int32 Seconds = TotalSeconds % 60;

		TitleText->SetText(FText::FromString(TEXT("排 版 成 篇  ·  印 成")));
		SubtitleText->SetText(FText::FromString(FString::Printf(TEXT("通关耗时：%02d 分 %02d 秒"), Minutes, Seconds)));
		BodyText->SetText(FText::FromString(TEXT("“若止印三二本，未为简易；若印数十百千本，则极为神速。”\n—— 沈括《梦溪笔谈》记毕昇活字印刷术\n\n一字一模，随取随排；活字千变，文脉长存。")));
		PrimaryButtonLabel->SetText(FText::FromString(TEXT("再玩一次")));
		PrimaryButton->SetVisibility(ESlateVisibility::Visible);
		ResetRoomButton->SetVisibility(ESlateVisibility::Collapsed);
		RestartButton->SetVisibility(ESlateVisibility::Collapsed);
	}
}

void UMTMenuWidget::HandlePrimaryClicked()
{
	if (!BoundGameMode.IsValid())
	{
		return;
	}

	if (CurrentState == EMTGameFlowState::Victory)
	{
		BoundGameMode->RestartGame();
	}
	else
	{
		BoundGameMode->StartGame();
	}
}

void UMTMenuWidget::HandleResetRoomClicked()
{
	if (BoundGameMode.IsValid())
	{
		BoundGameMode->ResetCurrentRoomBlocks();
		BoundGameMode->StartGame();
	}
}

void UMTMenuWidget::HandleRestartClicked()
{
	if (BoundGameMode.IsValid())
	{
		BoundGameMode->RestartGame();
	}
}

void UMTMenuWidget::HandleQuitClicked()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}
