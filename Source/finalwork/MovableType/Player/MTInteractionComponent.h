#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "MTInteractionComponent.generated.h"

class AMTTypeBlock;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnPromptChanged, const FText&, NewPrompt);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnHeldBlockChanged, AMTTypeBlock*, NewHeldBlock);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FMTOnFocusStateChanged, bool, bHasFocusedTarget);

UCLASS(ClassGroup = (MovableType), meta = (BlueprintSpawnableComponent))
class FINALWORK_API UMTInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UMTInteractionComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Interaction")
	void TryInteract();

	UFUNCTION(BlueprintCallable, Category = "MovableType|Interaction")
	bool HoldBlock(AMTTypeBlock* Block);

	UFUNCTION(BlueprintCallable, Category = "MovableType|Interaction")
	AMTTypeBlock* ReleaseHeldBlock();

	UFUNCTION(BlueprintPure, Category = "MovableType|Interaction")
	AMTTypeBlock* GetHeldBlock() const { return HeldBlock.Get(); }

	UFUNCTION(BlueprintPure, Category = "MovableType|Interaction")
	AActor* GetFocusedActor() const { return FocusedActor.Get(); }

	UFUNCTION(BlueprintCallable, Category = "MovableType|Interaction")
	void RefreshPromptNow();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Interaction")
	float TraceDistance = 360.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Interaction")
	float InteractCooldown = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Interaction")
	float HoldInterpSpeed = 18.0f;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Interaction")
	FMTOnPromptChanged OnPromptChanged;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Interaction")
	FMTOnHeldBlockChanged OnHeldBlockChanged;

	UPROPERTY(BlueprintAssignable, Category = "MovableType|Interaction")
	FMTOnFocusStateChanged OnFocusStateChanged;

protected:
	void UpdateFocusTrace();
	void UpdateHeldBlockTransform(float DeltaTime);
	void SetFocusedActor(AActor* NewFocus);

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Interaction")
	TObjectPtr<AActor> FocusedActor;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Interaction")
	TObjectPtr<AMTTypeBlock> HeldBlock;

	FText LastBroadcastPrompt;
	double LastInteractTimeSeconds = -10.0;
};
