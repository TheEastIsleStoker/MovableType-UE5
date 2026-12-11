#include "MovableType/UI/MTWorldLabelWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"
#include "Styling/CoreStyle.h"

TSharedRef<SWidget> UMTWorldLabelWidget::RebuildWidget()
{
	if (WidgetTree && WidgetTree->RootWidget == nullptr)
	{
		RootBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("WorldLabelBorder"));
		RootBorder->SetHorizontalAlignment(HAlign_Center);
		RootBorder->SetVerticalAlignment(VAlign_Center);

		LabelText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("WorldLabelText"));
		LabelText->SetJustification(ETextJustify::Center);

		RootBorder->SetContent(LabelText);
		WidgetTree->RootWidget = RootBorder;
	}

	ApplyPendingVisuals();
	return Super::RebuildWidget();
}

void UMTWorldLabelWidget::ConfigureLabel(const FText& InText, const FLinearColor& InTextColor, const FLinearColor& InBgColor, int32 InFontSize)
{
	PendingText = InText;
	PendingTextColor = InTextColor;
	PendingBgColor = InBgColor;
	PendingFontSize = FMath::Max(InFontSize, 8);
	ApplyPendingVisuals();
}

void UMTWorldLabelWidget::ApplyPendingVisuals()
{
	if (RootBorder)
	{
		RootBorder->SetBrushColor(PendingBgColor);
	}
	if (LabelText)
	{
		LabelText->SetText(PendingText);
		LabelText->SetColorAndOpacity(FSlateColor(PendingTextColor));
		LabelText->SetFont(FCoreStyle::GetDefaultFontStyle("Bold", PendingFontSize));
	}
}
