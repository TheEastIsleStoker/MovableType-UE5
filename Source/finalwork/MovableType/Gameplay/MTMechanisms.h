#pragma once

#include "CoreMinimal.h"
#include "MovableType/Gameplay/MTMechanismBase.h"
#include "MTMechanisms.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;

UCLASS(Blueprintable)
class FINALWORK_API AMTBridgeMechanism : public AMTMechanismBase
{
	GENERATED_BODY()

public:
	AMTBridgeMechanism();

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Bridge")
	TObjectPtr<USceneComponent> RootScene;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Bridge")
	TObjectPtr<UStaticMeshComponent> BridgeMesh;

protected:
	virtual void UpdateTransition(float Alpha) override;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> BridgeMIDs;

	FVector InitialBridgeScale = FVector(4.5f, 2.0f, 0.25f);
};

UCLASS(Blueprintable)
class FINALWORK_API AMTLiftMechanism : public AMTMechanismBase
{
	GENERATED_BODY()

public:
	AMTLiftMechanism();

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Lift")
	TObjectPtr<USceneComponent> RootScene;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|Lift")
	TObjectPtr<UStaticMeshComponent> PlatformMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|Lift")
	FVector ActiveRelativeOffset = FVector(0.0f, 0.0f, 340.0f);

protected:
	virtual void UpdateTransition(float Alpha) override;

	FVector StartRelativeLocation = FVector::ZeroVector;
};

UCLASS(Blueprintable)
class FINALWORK_API AMTHeavyGateMechanism : public AMTMechanismBase
{
	GENERATED_BODY()

public:
	AMTHeavyGateMechanism();

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|HeavyGate")
	TObjectPtr<USceneComponent> RootScene;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|HeavyGate")
	TObjectPtr<UStaticMeshComponent> PressurePadMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|HeavyGate")
	TObjectPtr<UStaticMeshComponent> HeavyWeightMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "MovableType|HeavyGate")
	TObjectPtr<UStaticMeshComponent> GateMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|HeavyGate")
	FVector WeightDropStartOffset = FVector(0.0f, 0.0f, 220.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|HeavyGate")
	FVector WeightRestOffset = FVector(0.0f, 0.0f, 52.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "MovableType|HeavyGate")
	FVector GateOpenOffset = FVector(0.0f, 0.0f, 360.0f);

protected:
	virtual void UpdateTransition(float Alpha) override;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> WeightMIDs;

	FVector InitialGateRelativeLocation = FVector::ZeroVector;
};
