#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "MTWorldLabelWidget.generated.h"

class UBorder;
class UTextBlock;

UCLASS(Blueprintable)
class FINALWORK_API UMTWorldLabelWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "MovableType|UI")
	void ConfigureLabel(const FText& InText, const FLinearColor& InTextColor, const FLinearColor& InBgColor, int32 InFontSize);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	void ApplyPendingVisuals();

	UPROPERTY(Transient)
	TObjectPtr<UBorder> RootBorder;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> LabelText;

	FText PendingText = FText::GetEmpty();
	FLinearColor PendingTextColor = FLinearColor(0.95f, 0.91f, 0.84f, 1.0f);
	FLinearColor PendingBgColor = FLinearColor(0.10f, 0.08f, 0.07f, 0.86f);
	int32 PendingFontSize = 48;
};
