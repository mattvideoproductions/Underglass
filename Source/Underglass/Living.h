#pragma once
#include "GameFramework/Actor.h"
#include "Living.generated.h"
class UStaticMesh; class UStaticMeshComponent; class UInstancedStaticMeshComponent; class AJelly;
/** True when P is farther than R from both the jelly and the lens: the only places where sub-pixel updates may be skipped. */
bool UGOutOfReach(const UObject* Ctx,const FVector& P,float R=2800.f);

/** Anything that gives way under the jelly. The jelly asks how fast the surface moves and hands back the force it applied. */
UCLASS(Abstract) class UNDERGLASS_API AYield : public AActor
{
	GENERATED_BODY()
public:
	virtual FVector SurfaceVelocity(const FVector& P) const { return FVector::ZeroVector; }
	virtual void Load(const FVector& P,const FVector& Impulse,float Dt) {}
	virtual void Struck(const FVector& P,const FVector& Vel,float Speed,bool bFrost) {}
};

/** Many copies of one mesh in one draw. Used for panes, bricks, moss, grass. */
UCLASS() class UNDERGLASS_API AUGInstances : public AActor
{
	GENERATED_BODY()
public:
	AUGInstances(); virtual void OnConstruction(const FTransform& T) override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TObjectPtr<UStaticMesh> Mesh; UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FTransform> Items; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bSolid=true; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bShadow=true; UPROPERTY(EditAnywhere,BlueprintReadWrite) FName Tag;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Ism;
};

/** A cap that compresses, throws the jelly and puffs spores. */
UCLASS() class UNDERGLASS_API AMushroom : public AYield
{
	GENERATED_BODY()
public:
	AMushroom(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override;
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Bounce=1.f; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bGlows=false; UPROPERTY() TObjectPtr<class UPointLightComponent> Light;
	float Glow=0;
private:
	FVector Home; FQuat HomeR; float H=180,D=0,DV=0,Fz=0,Arm=0,Hit=0; FVector2D Lean=FVector2D::ZeroVector,LeanV=FVector2D::ZeroVector,LeanF=FVector2D::ZeroVector; bool bRest=true;
};

/** A big leaf on a hinge: carries the jelly, sags with weight, springs back, sheds its dew. */
UCLASS() class UNDERGLASS_API ALeaf : public AYield
{
	GENERATED_BODY()
public:
	ALeaf(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override; virtual void Load(const FVector& P,const FVector& I,float Dt) override;
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<USceneComponent> Root; UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Stiff=1.f; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Grown=1.f; UPROPERTY(EditAnywhere,BlueprintReadWrite) float FullScale=1.f; float GrowTo=1.f;
private:
	FQuat HomeR; FVector W=FVector::ZeroVector,Tq=FVector::ZeroVector,Rot=FVector::ZeroVector; bool bRest=false;
};

/** Core plus separate petals. Hits tear petals loose; they flutter down and stay. */
UCLASS() class UNDERGLASS_API AFlower : public AYield
{
	GENERATED_BODY()
public:
	AFlower(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual void Load(const FVector& P,const FVector& I,float Dt) override;
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Core; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Petals; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Open=1.f; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bWakesWithGlow=false; float OpenTo=1.f; UPROPERTY() TObjectPtr<class UPointLightComponent> Light;
	void Shed(int32 I,const FVector& V);
private:
	TArray<FTransform> Rest; FVector2D B=FVector2D::ZeroVector,BV=FVector2D::ZeroVector; float Cool=0;
};

/** Thin things that fall like thin things: petals and dead leaves, with plate drag, tumble, ground friction and the wind the jelly makes. */
UCLASS() class UNDERGLASS_API ALitter : public AActor
{
	GENERATED_BODY()
public:
	ALitter(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; static ALitter* Get(const UWorld* W);
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FTransform> Leaves; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms; UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Meshes;
	void Add(int32 Kind,const FTransform& T,const FVector& V,const FVector& W); void Gust(const FVector& P,float R,float Pow); int32 Awake=0; float Ms=0;
private:
	struct FThin{FVector P,V,W;FQuat Q;FVector S;int32 Kind,Idx;float Still=0;bool Sleep=true;float Area=1;}; TArray<FThin> T; TWeakObjectPtr<AJelly> J; int32 Kinds=0;
};

/** A loose object with weight: thuds, scuffs up dust, can shatter into its real pieces. */
UCLASS() class UNDERGLASS_API AUGProp : public AYield
{
	GENERATED_BODY()
public:
	AUGProp(); virtual void BeginPlay() override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual void OnConstruction(const FTransform& T) override;
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Mass=10; UPROPERTY(EditAnywhere,BlueprintReadWrite) FString Pieces; UPROPERTY(EditAnywhere,BlueprintReadWrite) float BreakSpeed=0; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bOnlyFrostBreaks=false; UPROPERTY(EditAnywhere,BlueprintReadWrite) FName Stuff="clay"; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bFixed=false;
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnBroke,AUGProp*); FOnBroke OnBroke; bool bBroken=false; UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Keep; void Shatter(const FVector& P,const FVector& V,float Speed);
	UFUNCTION() void OnHit(UPrimitiveComponent* Me,AActor* Other,UPrimitiveComponent* O,FVector I,const FHitResult& H);
private:
	float LastHit=-9;
};
