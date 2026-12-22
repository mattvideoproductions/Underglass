#pragma once
#include "Living.h"
#include "ProceduralMeshComponent.h"
#include "Bough.generated.h"
class UStaticMesh; class UStaticMeshComponent; class UInstancedStaticMeshComponent; class UProceduralMeshComponent; class AJelly; class ALemon;

/** A vertex of a bark tube in rest pose, and the rod it rides on. */
struct FBarkVert { FVector P,N; int32 Seg; float F; };
struct FBark { TArray<FBarkVert> V; TArray<int32> Tri; TArray<FVector2D> UV; TArray<FLinearColor> Col; TArray<FProcMeshTangent> Tan; };

/**
 * One limb of the lemon tree: a chain of rigid rods joined by bending springs (stiffness from radius^4), solved implicitly in joint angles,
 * so it can never stretch or blow up. It takes the jelly's real impulses, hands back its real surface speed, throws from stored energy, and cracks under a giant.
 */
UCLASS() class UNDERGLASS_API ABough : public AYield
{
	GENERATED_BODY()
public:
	ABough(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	virtual FVector SurfaceVelocity(const FVector& P) const override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Id=0; UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector Root; UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector Mid; UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector End;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) float R0=62; UPROPERTY(EditAnywhere,BlueprintReadWrite) float R1=30; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Sag=340; UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Leaves=150; UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Blossoms=14;
	/** fraction along the limb; negative = an unripe one */
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<float> Fruit; UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bWire=false;
	FVector At(float Frac) const; FVector Vel(float Frac) const; float TopR(float Frac) const; FVector Tip() const { return At(1); } float Deflect() const; float Energy() const; float Speed() const; void Kick(float Frac,const FVector& Impulse);
	bool bBroken=false; float TouchAge=9,TouchFrac=0,MaxDef=0,SettleT=0,LandT=-1,Ms=0; bool bAwake=false;
	static ABough* Find(const UWorld* W,int32 Id); static float Lean; static FVector LeanBase; static FVector Leant(const FVector& P);
private:
	static const int32 NS=12;
	FVector Rest[NS+1],P[NS+1],PV[NS+1],Ax[NS*2]; FQuat R[NS]; float Q[NS*2]={},W[NS*2]={},K[NS*2]={},Mass[NS+1]={},Anti[NS+1]={},Rad[NS+1]={}; FVector Floor[NS+1]; bool bFloor[NS+1]={};
	FVector Imp=FVector::ZeroVector,ImpP=FVector::ZeroVector,LoadF=FVector::ZeroVector; float ImpW=0,LoadM=0,LoadFr=0,Still=0,BreakA=0,BreakW=0,BreakTo=0,Cool=0,CreakCool=0,LastTipVz=0; bool bBound=false;
	FBark Bark; UPROPERTY() TObjectPtr<UProceduralMeshComponent> Skin; FVector Posed[NS+1]={}; TArray<FVector> VBuf,NBuf;
	struct FRide{FTransform Rel;int32 Seg;float F;int32 Kind,Idx;bool Gone=false; float A=0,AV=0; FVector Axis=FVector::ForwardVector;}; TArray<FRide> Ride; float RustleCool=0; int32 Torn=0; void Brush(float Dt); UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms;
	struct FCap{int32 Seg;FVector A,B;float Wd,Ht;}; TArray<FCap> Caps; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> CapC;
	struct FHang{TWeakObjectPtr<ALemon> L;float Frac,Len,Thr,M;FVector2D Sw,SwV;bool On;}; TArray<FHang> Hang; UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Stalks;
	TWeakObjectPtr<AJelly> J;
	void Fk(); void Step(float H); void Pose(); FVector Skinned(int32 Seg,float F,const FVector& Pt) const; FQuat SkinRot(int32 Seg,float F) const; void Frac2Seg(float Fr,int32& I,float& F) const; int32 NearestSeg(const FVector& Pt,float& Fr) const;
	void Grow(); void Break(); void Drop(int32 I,const FVector& V); void Shake(const FVector& Pt,float S); void Ground();
};

/** The trunk in its cracked pot: static bark, the grafting scar, the fork that holds the nest. */
UCLASS() class UNDERGLASS_API ATreeTrunk : public AActor
{
	GENERATED_BODY()
	float Quiet=0; int32 Gift=0;
public:
	ATreeTrunk(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FVector> Spine; UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<float> Radii; UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FVector> Stubs; UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Leaves=200; UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector Crown;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Skin; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms;
private: float Drift=1.f,Shown=0; int32 Drifted=0;
};

/** A hanging ivy strand: catch it with E and swing. The hold is a true rope (it can go slack, never stretches) and W A S D pumps it. */
UCLASS() class UNDERGLASS_API AVine : public AActor
{
	GENERATED_BODY()
public:
	AVine(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Bough=-1; UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector Anchor; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Length=2000;
	bool bHeld=false; FVector SwingV() const { return HV; } FVector SwingP() const { return H; }
private:
	static const int32 NN=28;
	FVector X[NN],Xp[NN]; FVector H=FVector::ZeroVector,HV=FVector::ZeroVector; float Hs=0,Cool=0,SwingSnd=0; bool bSpaceWas=false,bAsleep=false; FBark Rope; TArray<FVector> Off;
	struct FLf{int32 N;FTransform Rel;}; TArray<FLf> Lf; UPROPERTY() TObjectPtr<UProceduralMeshComponent> Skin; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Ivy; TWeakObjectPtr<AJelly> J; TWeakObjectPtr<ABough> Bo;
	void Draw();
};

/** A lemon: hangs by a dry stalk, falls when the limb whips, is heavy, rolls, and splits to juice when frozen and struck. */
UCLASS() class UNDERGLASS_API ALemon : public AUGProp
{
	GENERATED_BODY()
public:
	virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override;
	UPROPERTY() bool bRipe=true; bool bHanging=true,bSplit=false; TFunction<void(const FVector&,float)> Knocked;
	void Fall(const FVector& V); void Split(const FVector& P,const FVector& V);
};
