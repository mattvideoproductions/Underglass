#pragma once
#include "GameFramework/Actor.h"
#include "ProceduralMeshComponent.h"
#include "Crisp.generated.h"
class UProceduralMeshComponent; class UInstancedStaticMeshComponent; class UMaterialInterface; class AJelly;

namespace CrispDim { constexpr int32 GX=5,GY=9,NN=GX*GY,RC=11,RR=37; }

/**
 * The big dead leaves: thin shells simulated on the CPU. Dry ones crease, tear along their veins and crumble;
 * wet ones go limp and cling; honey glues them on; frost shatters them. Asleep until something comes near.
 */
UCLASS() class UNDERGLASS_API ACrisp : public AActor
{
	GENERATED_BODY()
public:
	ACrisp(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	static ACrisp* Get(const UWorld* W);
	/** How many leaves the jelly is wearing. Three or more and hunters should lose sight of it. */
	static int32 Coat(const UWorld* W);
	UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FTransform> Items;
	int32 Add(const FTransform& T);

	struct FLink{int32 A,B;float K;}; struct FBend{int32 A,B,C;float K;};
	struct FTear{FVector2f At,Nv;float D=0;};
	struct FPiece
	{
		FVector X[CrispDim::NN],Prev[CrispDim::NN],Dir[CrispDim::NN]; TArray<int32> Quads; TArray<float> H0; TBitArray<> Act;
		float Grind=0; bool Stuck=false,Gone=false; float StuckT=0;
	};
	struct FSec{TArray<FVector> P,N;TArray<int32> I;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<struct FProcMeshTangent> T;};
	struct FLeaf
	{
		int32 Kind=0; float Len=200; FVector Rest[CrispDim::NN]; TArray<float> LinkRest,H00; float Crease[CrispDim::NN]={}; TArray<FPiece> Pieces; TArray<FTear> Tears;
		float Gz[CrispDim::NN]={}; FVector2f Gp[CrispDim::NN]; int32 Cursor=0; bool Awake=false,Built=false,Over=false,Frozen=false; float Still=0,Wet=0,WetT=0,Bend=0; FVector Mid=FVector::ZeroVector,Home=FVector::ZeroVector;
		UProceduralMeshComponent* Mesh=nullptr; TArray<float> Line; TArray<FSec> Out; FVector Drawn[CrispDim::NN];
	};
	TArray<TUniquePtr<FLeaf>> Leaves;
	// readings
	int32 Flakes=0,Torn=0,Crackles=0; float Ms=0,MsSum=0,SimMs=0,DrawMs=0,UpMs=0; int32 MsN=0,Nan=0,AwakeN=0;
	float MaxBend() const; int32 MaxPieces() const; int32 StuckCount() const; int32 StuckKind(bool bWet) const;
	void Clear();
private:
	TArray<FLink> Links; TArray<FBend> Bends; TWeakObjectPtr<AJelly> J; bool bBound=false;
	UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Meshes; UPROPERTY() TObjectPtr<UMaterialInterface> Mat; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Chips;
	struct FChip{FVector P,V,W;FQuat Q;float S,Age=0;bool Live=true;}; TArray<FChip> C; int32 NextChip=0;
	float Radius[96]={}; FVector Centre=FVector::ZeroVector; float Rh=50,Rv=50; bool WasClench=false; float ClenchT=0,SoundBudget=12;
	void Shape(); void Sim(FLeaf& Lf,float Dt); void Ground(FLeaf& Lf,int32 Count); void Draw(FLeaf& Lf); void Shell(FLeaf& Lf); void Upload(FLeaf& Lf); void Damage(FLeaf& Lf,int32 Pc,const FVector& At,float Amount);
	bool Split(FLeaf& Lf,int32 Pc,int32 Tear); void Crumble(FLeaf& Lf,int32 Pc,float Frosty); void Stick(FLeaf& Lf,int32 Pc); void Peel(float Power,bool bHoneyToo); void Crackle(const FVector& At,float Vol,bool bFrost);
	void Activate(FPiece& Pc); void OnJelly(const struct FJellyEvent& E); float SurfaceR(const FVector& Local) const; FQuat BodyQ() const;
};
