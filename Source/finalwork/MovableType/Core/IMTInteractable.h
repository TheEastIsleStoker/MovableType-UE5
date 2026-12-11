#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "IMTInteractable.generated.h"

UINTERFACE(MinimalAPI, Blueprintable)
class UMTInteractable : public UInterface
{
	GENERATED_BODY()
};

class FINALWORK_API IMTInteractable
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "MovableType|Interaction")
	bool CanInteract(AActor* Interactor) const;

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "MovableType|Interaction")
	FText GetInteractPrompt(AActor* Interactor) const;

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "MovableType|Interaction")
	void OnInteract(AActor* Interactor);

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "MovableType|Interaction")
	void SetHighlighted(bool bHighlight);
};
