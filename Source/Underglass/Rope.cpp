#include "Rope.h"
#include "Components/InstancedStaticMeshComponent.h"
void FUGRope::Init(UInstancedStaticMeshComponent*Ism,const FVector&A,const FVector&B,float L,int32 N)
{
	Len=L;X.SetNum(N);for(int i=0;i<N;i++)X[i]=FMath::Lerp(A,B,i/float(N-1));Px=X;First=Ism->GetInstanceCount();for(int i=0;i+1<N;i++)Ism->AddInstance(FTransform::Identity,true);Step(Ism,A,B,L,.016f);
}
bool FUGRope::Step(UInstancedStaticMeshComponent*Ism,const FVector&A,const FVector&B,float L,float Dt,float W)
{
	const int N=X.Num();if(N<2)return false;Len=L;const float Seg=FMath::Max(L,(float)FVector::Dist(A,B))/(N-1);float Moved=FVector::DistSquared(X[0],A)+FVector::DistSquared(X.Last(),B);
	for(int i=1;i+1<N;i++){const FVector v=(X[i]-Px[i])*.96f;Px[i]=X[i];X[i]+=v+FVector(0,0,-980*Dt*Dt);}
	X[0]=A;X.Last()=B;for(int it=0;it<10;it++){for(int i=0;i+1<N;i++){FVector d=X[i+1]-X[i];const float l=d.Size();if(l<=Seg||l<.01f)continue;d*=(l-Seg)/l;const bool a=i>0,b=i+2<N;if(a&&b){X[i]+=d*.5f;X[i+1]-=d*.5f;}else if(a)X[i]+=d;else if(b)X[i+1]-=d;}}
	for(int i=1;i+1<N;i++)Moved+=FVector::DistSquared(X[i],Px[i]);
	for(int i=0;i+1<N;i++){const FVector d=X[i+1]-X[i];const float l=FMath::Max(.1f,(float)d.Size());Ism->UpdateInstanceTransform(First+i,FTransform(FRotationMatrix::MakeFromZ(d/l).ToQuat(),(X[i]+X[i+1])*.5f,FVector(W,W,(l+1)/100)),true,false,true);}
	return Moved>.05f;
}
