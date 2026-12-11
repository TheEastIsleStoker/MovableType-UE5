#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MovableType/Core/MTGameplayTypes.h"
#include "MTMechanismBase.generated.h"

class UNiagaraSystem;
class USoundBase;

UCLASS(Abstract, Blueprintable)
class FINALWORK_API AMTMechanismBase : public AActor
{
	GENERATED_BODY()

public:
	AMTMechanismBase();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category = "MovableType|Mechanism")
	virtual void SetActivated(bool bNewActive, EMTCharType SourceChar);

	UFUNCTION(BlueprintPure, Category = "MovableType|Mechanism")
	bool IsActivated() const { return bIsActivated; }

	UFUNCTION(BlueprintPure, Category = "MovableType|Mechanism")
	float GetTransitionAlpha() const { return TransitionAlpha; }

	UFUNCTION(BlueprintImplementableEvent, Category = "MovableType|Mechanism")
	void BP_OnActivationChanged(bool bActive);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Mechanism")
	EMTCharType RequiredCharType = EMTCharType::None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Mechanism", meta = (ClampMin = "0.05"))
	float TransitionDuration = 0.8f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|FX")
	TObjectPtr<UNiagaraSystem> ActivateVFX;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> ActivateSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Audio")
	TObjectPtr<USoundBase> DeactivateSound;

protected:
	virtual void UpdateTransition(float Alpha) {}

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Mechanism")
	bool bIsActivated = false;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "MovableType|Mechanism")
	float TransitionAlpha = 0.0f;
};
