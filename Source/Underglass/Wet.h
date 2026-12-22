#pragma once
#include "GameFramework/Actor.h"
#include "Wet.generated.h"
namespace UGWet { constexpr float LoX=-9900,LoY=-5800,LoZ=-2900,SX=19800,SY=11600,SZ=6400; }
/**
 * Where the world is wet. A coarse 3D field of water, simulated on the CPU and read by every surface material and by play:
 * wet things darken, shine and pool in their own low spots, dust does not rise from them, the jelly slides further on them.
 * Water runs down, spreads along, soaks in and dries.
 */
UCLASS() class UNDERGLASS_API AWet : public AActor
{
	GENERATED_BODY()
public:
	AWet(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; static AWet* Get(const UWorld* W);
	void Add(const FVector& P,float Radius,float Amount); /** rub the dust off */ void Wipe(const FVector& P,float Radius,float Amount); float At(const FVector& P) const;
	/** A running source: pours for Seconds, water walks downhill over real surfaces. */
	void Pour(const FVector& P,const FVector& V,float Rate,float Seconds);
	enum { NX=192, NY=112, NZ=64 };
	UPROPERTY() TObjectPtr<class UTextureRenderTargetVolume> Tex; UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Blobs; float Ms=0;
private:
	TArray<uint8> A; TArray<uint16> Damp; TArray<uint8> Clean; bool bDirty=true; float Acc=0,Carry=0; int32 Slice=0;
	struct FRun{FVector P,V;float Vol;float Age=0;bool Air=true;}; TArray<FRun> Runs; struct FPour{FVector P,V;float Rate,Left,Acc=0;bool Born=false;}; TArray<FPour> Pours;
	void Upload(); template<class F> void Cells(const FVector& P,float R,F&& Fn);
};
