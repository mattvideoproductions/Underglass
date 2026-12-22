#pragma once
#include "CoreMinimal.h"
class UInstancedStaticMeshComponent;
/** A thread: a short Verlet chain between two moving ends, drawn as twine. The load is carried elsewhere; this is what you see. */
struct FUGRope
{
	TArray<FVector> X,Px; float Len=0; int32 First=-1;
	void Init(UInstancedStaticMeshComponent* Ism,const FVector& A,const FVector& B,float Length,int32 N=12);
	/** false once nothing moves, so a still thread costs nothing */
	bool Step(UInstancedStaticMeshComponent* Ism,const FVector& A,const FVector& B,float Length,float Dt,float Width=.035f);
};
