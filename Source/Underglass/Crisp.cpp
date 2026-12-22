#include "Crisp.h"
#include "Jelly.h"
#include "Goo.h"
#include "Wet.h"
#include "Sound_.h"
#include "Bot.h"
#include "Underglass.h"
#include "ProceduralMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Async/ParallelFor.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundWave.h"

using namespace CrispDim;
namespace Crs
{
	constexpr float Skin=3.6f; // the boards stand proud of their collision by their relief
	// outlines copied from Tools/art/flora/species.py so the painted veins and the blade edge agree
	struct FKind{float WMax;TArray<FVector2f> Prof;float LobeN,LobeA,LobeP,TeethN,TeethA,U0;};
	const FKind Kinds[3]={
		{.32f,{{0,.06f},{.12f,.38f},{.35f,.8f},{.6f,1},{.8f,.82f},{.93f,.48f},{1,.06f}},4,.42f,.15f,0,0,0},
		{.33f,{{0,.08f},{.18f,.72f},{.42f,1},{.68f,.8f},{.88f,.34f},{1,.02f}},0,0,0,11,.10f,.333f},
		{.13f,{{0,.1f},{.15f,.65f},{.4f,1},{.65f,.82f},{.85f,.42f},{1,.02f}},0,0,0,20,.05f,.667f}};
	float Prof(const FKind& K,float t){t=FMath::Clamp(t,0.f,1.f);for(int32 i=1;i<K.Prof.Num();i++)if(t<=K.Prof[i].X){const float f=(t-K.Prof[i-1].X)/(K.Prof[i].X-K.Prof[i-1].X);return FMath::Lerp(K.Prof[i-1].Y,K.Prof[i].Y,FMath::Lerp(f,f*f*(3-2*f),.6f));}return K.Prof.Last().Y;}
	float HalfW(const FKind& K,float t)
	{
		float w=Prof(K,t);if(K.TeethN>0)w*=1+K.TeethA*(FMath::Pow(FMath::Frac(t*K.TeethN),1.6f)-.45f)*FMath::SmoothStep(.06f,.2f,t)*(1-FMath::SmoothStep(.9f,1.f,t));
		if(K.LobeN>0)w*=1-K.LobeA+K.LobeA*FMath::Pow(FMath::Abs(FMath::Sin(UE_PI*(t*K.LobeN+K.LobeP))),.55f);return w*K.WMax;
	}
	float Env(const FKind& K,float t){return FMath::Max(Prof(K,t)*K.WMax*1.04f,K.WMax*.16f);}
	float Hash(float x,float y){return FMath::Frac(FMath::Sin(x*127.1f+y*311.7f)*43758.5453f);}
	float Noise(float x,float y){const float ix=FMath::FloorToFloat(x),iy=FMath::FloorToFloat(y);float fx=x-ix,fy=y-iy;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);return FMath::Lerp(FMath::Lerp(Hash(ix,iy),Hash(ix+1,iy),fx),FMath::Lerp(Hash(ix,iy+1),Hash(ix+1,iy+1),fx),fy);}
	// render vertex -> leaf coordinates and the 16 sim nodes that carry it
	struct FLv{float t,u,x,gx,gy;};
	const TArray<FLv>& Verts(int32 Kind)
	{
		static TArray<FLv> V[3];if(V[Kind].Num())return V[Kind];const FKind& K=Kinds[Kind];V[Kind].SetNum(RR*RC);
		for(int32 r=0;r<RR;r++)for(int32 c=0;c<RC;c++){FLv& v=V[Kind][r*RC+c];v.t=(float)r/(RR-1);v.u=2.f*c/(RC-1)-1;v.x=v.u*HalfW(K,v.t);v.gx=FMath::Clamp((v.x/Env(K,v.t)+1)*.5f*(GX-1),0.f,GX-1.001f);v.gy=FMath::Clamp(v.t*(GY-1),0.f,GY-1.001f);}
		return V[Kind];
	}
	constexpr int32 NQ=(RR-1)*(RC-1);
	FVector G2F(const Gel::V3& a){return FVector(a.x,a.y,a.z);}
}
using namespace Crs;

ACrisp* ACrisp::Get(const UWorld* W){for(TActorIterator<ACrisp>It(W);It;++It)return *It;return nullptr;}
int32 ACrisp::Coat(const UWorld* W){const ACrisp* A=Get(W);return A?A->StuckCount():0;}
ACrisp::ACrisp()
{
	PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.TickGroup=TG_PostPhysics;RootComponent=CreateDefaultSubobject<USceneComponent>("Root");RootComponent->SetMobility(EComponentMobility::Movable);
	auto Id=[](int32 x,int32 y){return y*GX+x;};
	for(int32 y=0;y<GY;y++)for(int32 x=0;x<GX;x++)
	{
		if(x+1<GX)Links.Add({Id(x,y),Id(x+1,y),1.f});if(y+1<GY)Links.Add({Id(x,y),Id(x,y+1),1.f});
		if(x+1<GX&&y+1<GY){Links.Add({Id(x,y),Id(x+1,y+1),.6f});Links.Add({Id(x+1,y),Id(x,y+1),.6f});}
		if(x>0&&x+1<GX)Bends.Add({Id(x-1,y),Id(x,y),Id(x+1,y),x==GX/2?.35f:.5f});
		if(y>0&&y+1<GY)Bends.Add({Id(x,y-1),Id(x,y),Id(x,y+1),x==GX/2?.75f:.45f});
		if(y>1&&y+2<GY&&x==GX/2)Bends.Add({Id(x,y-2),Id(x,y),Id(x,y+2),.4f});
	}
}
void ACrisp::BeginPlay()
{
	Super::BeginPlay();Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Lanes/touch/M_Crisp.M_Crisp"),nullptr,LOAD_NoWarn);if(!Mat)Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mat/MI_flora_deadleaf.MI_flora_deadleaf"));
	Chips=NewObject<UInstancedStaticMeshComponent>(this);Chips->SetupAttachment(RootComponent);Chips->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Mesh/SM_DeadLeafC.SM_DeadLeafC")));Chips->SetCollisionEnabled(ECollisionEnabled::NoCollision);Chips->SetMobility(EComponentMobility::Movable);Chips->SetUsingAbsoluteLocation(true);Chips->SetCastShadow(true);Chips->RegisterComponent();
	for(const FTransform& T:Items)Add(T);
	UGPreloadSounds();
}
FQuat ACrisp::BodyQ() const
{
	const float* q=J->Body.Q;const FMatrix M(FVector(q[0],q[3],q[6]),FVector(q[1],q[4],q[7]),FVector(q[2],q[5],q[8]),FVector::ZeroVector);return FQuat(M).GetNormalized();
}
void ACrisp::Clear()
{
	for(auto& Lf:Leaves)if(Lf->Mesh)Lf->Mesh->DestroyComponent();Leaves.Reset();Meshes.Reset();C.Reset();NextChip=0;if(Chips)Chips->ClearInstances();Flakes=Torn=0;
}
int32 ACrisp::Add(const FTransform& T)
{
	auto Lf=MakeUnique<FLeaf>();const int32 Me=Leaves.Num();FRandomStream Rs(Me*131+7);Lf->Kind=Me%3;const FKind& K=Kinds[Lf->Kind];Lf->Len=FMath::Clamp((float)T.GetScale3D().X*(Lf->Kind==2?235.f:205.f),90.f,260.f);
	const float Ln=Lf->Len,Cup=Rs.FRandRange(1.3f,2.3f)*(Lf->Kind==2?2.6f:1.f),Curl=Rs.FRandRange(.9f,1.9f)*(Rs.FRand()<.8f?1:-.6f),Tw=Rs.FRandRange(-.35f,.35f),Ph=Rs.FRandRange(0,6.f);const FQuat Q=FRotator(0,T.Rotator().Yaw,0).Quaternion();
	float Low=1e9f;
	for(int32 y=0;y<GY;y++)for(int32 x=0;x<GX;x++)
	{
		const float t=(float)y/(GY-1),u=2.f*x/(GX-1)-1,xx=u*Env(K,t);const float z=Cup*xx*xx+Curl*.42f*FMath::Square(t-.45f)+.09f*(Noise(t*3.1f+Ph,u*2.3f)-.5f)+.045f*u*u*FMath::Sin(t*9+Ph);
		const float a=Tw*(t-.5f);const FVector Loc((t-.5f)*Ln,(-(xx*FMath::Cos(a)-z*FMath::Sin(a)))*Ln,(xx*FMath::Sin(a)+z*FMath::Cos(a))*Ln);const int32 i=y*GX+x;Lf->Rest[i]=Loc;Low=FMath::Min(Low,(float)Loc.Z);
	}
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(Crisp),false,this);const FVector At=T.GetLocation();float Lift=-1e9f;
	FPiece Pc;
	for(int32 i=0;i<NN;i++)
	{
		const FVector W=At+Q.RotateVector(Lf->Rest[i]-FVector(0,0,Low));FHitResult H;const float g=GetWorld()->LineTraceSingleByChannel(H,FVector(W.X,W.Y,At.Z+60),FVector(W.X,W.Y,At.Z-160),ECC_GameTraceChannel1,Qp)?H.ImpactPoint.Z:At.Z-6;
		Lf->Gz[i]=g;Lf->Gp[i]=FVector2f(W.X,W.Y);Pc.X[i]=W;
	}
	// rest it on the highest thing under it, but never float more than its own curl
	TArray<float> Gs,Fl;for(int32 i=0;i<NN;i++){Gs.Add(Lf->Gz[i]+Skin-(Pc.X[i].Z-At.Z));Fl.Add(Lf->Gz[i]);}Gs.Sort();Fl.Sort();const float Base=FMath::Min(Gs[NN-3],Fl[NN/2]+Skin+30);
	for(int32 i=0;i<NN;i++){Pc.X[i].Z=FMath::Max((float)(Pc.X[i].Z-At.Z)+Base,Lf->Gz[i]+Skin);Pc.Prev[i]=Pc.X[i];Pc.Dir[i]=FVector::UpVector;Lf->Rest[i]=Pc.X[i];Lf->Mid+=Pc.X[i]/NN;}
	Lf->Home=Lf->Mid;
	for(const FLink& k:Links)Lf->LinkRest.Add(FVector::Dist(Pc.X[k.A],Pc.X[k.B]));
	Pc.Act.Init(true,NN);for(int32 q=0;q<NQ;q++)Pc.Quads.Add(q);
	Pc.H0.SetNumZeroed(Bends.Num());for(int32 b=0;b<Bends.Num();b++){const FBend& d=Bends[b];const int32 m=d.B,x=m%GX,y=m/GX;const FVector Ax=Pc.X[y*GX+FMath::Min(x+1,GX-1)]-Pc.X[y*GX+FMath::Max(x-1,0)],Ay=Pc.X[FMath::Min(y+1,GY-1)*GX+x]-Pc.X[FMath::Max(y-1,0)*GX+x];Pc.Dir[m]=FVector::CrossProduct(Ay,Ax).GetSafeNormal();if(Pc.Dir[m].Z<0)Pc.Dir[m]*=-1;Pc.H0[b]=FVector::DotProduct(Pc.X[d.B]-(Pc.X[d.A]+Pc.X[d.C])*.5f,Pc.Dir[m]);}
	Lf->H00=Pc.H0;Lf->Pieces.Add(MoveTemp(Pc));
	// weak lines along the veins: side veins climb from the midrib toward the tip
	auto Tr=[&](float ay,float ax,float dx,float dy){Lf->Tears.Add({FVector2f(ax,ay),FVector2f(-dy,dx).GetSafeNormal(),0});};
	const float s=Rs.FRand()<.5f?1.f:-1.f;
	Tr(.42f+Rs.FRandRange(-.06f,.06f),0,s*.75f,.66f);Tr(.60f+Rs.FRandRange(-.05f,.05f),0,-s*.8f,.6f);Tr(.5f,Rs.FRandRange(-.02f,.02f),.08f,1);Tr(.28f+Rs.FRandRange(-.04f,.04f),0,1,s*.18f);Tr(.76f,0,s*.9f,.44f);
	auto* M=NewObject<UProceduralMeshComponent>(this);M->SetupAttachment(RootComponent);M->SetUsingAbsoluteLocation(true);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->bUseAsyncCooking=true;M->SetCastShadow(true);M->bAffectDistanceFieldLighting=false;M->bReceivesDecals=false;M->RegisterComponent();Meshes.Add(M);Lf->Mesh=M;
	for(int32 i=0;i<NN;i++)Lf->Drawn[i]=Lf->Rest[i];Leaves.Add(MoveTemp(Lf));Draw(*Leaves.Last());return Me;
}

// ---- drawing
void ACrisp::Draw(FLeaf& Lf){Shell(Lf);Upload(Lf);}
void ACrisp::Upload(FLeaf& Lf)
{
	if(!Lf.Mesh)return;const bool Fresh=!Lf.Built;if(Fresh)Lf.Mesh->ClearAllMeshSections();
	for(int32 p=0;p<Lf.Out.Num();p++)
	{
		FSec& O=Lf.Out[p];if(!O.P.Num()){if(!Fresh&&Lf.Mesh->GetProcMeshSection(p))Lf.Mesh->SetMeshSectionVisible(p,false);continue;}
		FProcMeshSection* S=Fresh?nullptr:Lf.Mesh->GetProcMeshSection(p);
		if(!S||S->ProcVertexBuffer.Num()!=O.P.Num()){Lf.Mesh->CreateMeshSection_LinearColor(p,O.P,O.I,O.N,O.UV,O.C,O.T,false);if(Mat)Lf.Mesh->SetMaterial(p,Mat);}else Lf.Mesh->UpdateMeshSection_LinearColor(p,O.P,O.N,O.UV,O.C,O.T);
		Lf.Mesh->SetMeshSectionVisible(p,true);
	}
	Lf.Built=true;
}
/** pure geometry: safe on any thread */
void ACrisp::Shell(FLeaf& Lf)
{
	const auto& V=Verts(Lf.Kind);const FKind& K=Kinds[Lf.Kind];const float Ln=Lf.Len;
	if(Lf.Line.Num()!=V.Num()){Lf.Line.SetNumZeroed(V.Num());for(int32 v=0;v<V.Num();v++){const FLv& q=V[v];float line=0;for(int32 k=0;k<14;k++){const float a=Hash(k,Lf.Len)*6.283f,cx=(Hash(k+.3f,Lf.Len)-.5f)*K.WMax*1.6f,cy=Hash(k+.7f,Lf.Len),len=.05f+.1f*Hash(k+.9f,3.f);const float dx=q.x-cx,dy=q.t-cy,al=dx*FMath::Cos(a)+dy*FMath::Sin(a),ac=FMath::Abs(-dx*FMath::Sin(a)+dy*FMath::Cos(a)+.012f*(Noise(al*40,k)-.5f));if(FMath::Abs(al)<len)line=FMath::Max(line,(1-FMath::SmoothStep(.004f,.014f,ac))*(1-FMath::Square(al/len)));}Lf.Line[v]=line;}}
	TArray<FVector> Pos,Nrm,Tng;TArray<int32> Tri,Map;Lf.Out.SetNum(Lf.Pieces.Num());
	for(int32 p=0;p<Lf.Pieces.Num();p++)
	{
		const FPiece& Pc=Lf.Pieces[p];FSec& O=Lf.Out[p];O.P.Reset();if(Pc.Gone||!Pc.Quads.Num())continue;
		TArray<FVector>& VP=O.P;TArray<FVector>& VN=O.N;TArray<FVector2D>& UV=O.UV;TArray<FLinearColor>& Col=O.C;TArray<FProcMeshTangent>& Tg=O.T;
		Map.Init(-1,RR*RC);Pos.Reset();Tri.Reset();TArray<int32> Src;
		auto Get=[&](int32 v){if(Map[v]<0){Map[v]=Pos.Num();const FLv& q=V[v];FVector s=FVector::ZeroVector;
			// the grid is mirrored at its borders by extrapolating along the last link
			const float gx=q.gx,gy=q.gy;const int32 ix=(int32)gx,iy=(int32)gy;float wx[4],wy[4];auto Cr=[](float f,float* w){const float f2=f*f,f3=f2*f;w[0]=.5f*(-f3+2*f2-f);w[1]=.5f*(3*f3-5*f2+2);w[2]=.5f*(-3*f3+4*f2+f);w[3]=.5f*(f3-f2);};Cr(gx-ix,wx);Cr(gy-iy,wy);
			auto Row=[&](int32 y){FVector r=FVector::ZeroVector;const FVector* X=&Pc.X[y*GX];for(int32 a=0;a<4;a++){const int32 x=ix+a-1;r+=wx[a]*(x<0?X[0]*2-X[1]:x>GX-1?X[GX-1]*2-X[GX-2]:X[x]);}return r;};
			for(int32 b=0;b<4;b++){const int32 y=iy+b-1;s+=wy[b]*(y<0?Row(0)*2-Row(1):y>GY-1?Row(GY-1)*2-Row(GY-2):Row(y));}
			Pos.Add(s);Src.Add(v);}return Map[v];};
		TArray<uint8> Has;Has.Init(0,NQ);for(int32 q:Pc.Quads)Has[q]=1;
		for(int32 q:Pc.Quads){const int32 r=q/(RC-1),c=q%(RC-1),a=r*RC+c;const int32 i00=Get(a),i01=Get(a+RC),i10=Get(a+1),i11=Get(a+RC+1);Tri.Append({i00,i01,i10,i10,i01,i11});}
		const int32 n=Pos.Num();Nrm.Init(FVector::ZeroVector,n);Tng.Init(FVector::ZeroVector,n);
		for(int32 i=0;i<Tri.Num();i+=3){const FVector f=FVector::CrossProduct(Pos[Tri[i+2]]-Pos[Tri[i]],Pos[Tri[i+1]]-Pos[Tri[i]]);for(int32 k=0;k<3;k++)Nrm[Tri[i+k]]+=f;}
		for(int32 i=0;i<n;i++){const int32 v=Src[i],c=v%RC;const int32 a=c>0&&Map[v-1]>=0?Map[v-1]:i,b=c<RC-1&&Map[v+1]>=0?Map[v+1]:i;Nrm[i]=Nrm[i].GetSafeNormal();FVector t=Pos[b]-Pos[a];t-=Nrm[i]*FVector::DotProduct(t,Nrm[i]);Tng[i]=t.GetSafeNormal();}
		// ragged torn edge: boundary vertices are nibbled inward
		TArray<uint8> Edge;Edge.Init(0,n);
		if(Lf.Pieces.Num()>1)for(int32 q:Pc.Quads){const int32 r=q/(RC-1),c=q%(RC-1),a=r*RC+c;
			auto Cut=[&](int32 nq,int32 v0,int32 v1){if(!Has[nq]){Edge[Map[v0]]=1;Edge[Map[v1]]=1;}};
			if(r>0)Cut(q-(RC-1),a,a+1);if(r<RR-2)Cut(q+(RC-1),a+RC,a+RC+1);if(c>0)Cut(q-1,a,a+RC);if(c<RC-2)Cut(q+1,a+1,a+RC+1);}
		TArray<FVector2f> Shift;Shift.Init(FVector2f::ZeroVector,n);
		for(int32 i=0;i<n;i++)if(Edge[i])
		{
			const FLv& q=V[Src[i]];float Best=.05f,f0=0;FVector2f Nv=FVector2f::ZeroVector;for(const FTear& T:Lf.Tears){if(T.D<10)continue;const float f=FVector2f::DotProduct(FVector2f(q.x,q.t)-T.At,T.Nv)+.045f*(Noise(q.x*19,q.t*19)-.5f)+.02f*(Noise(q.x*60,q.t*60)-.5f);if(FMath::Abs(f)<Best){Best=FMath::Abs(f);f0=f;Nv=T.Nv;}}
			// onto the line, with fine fibres sticking out of it
			Shift[i]=Nv*(-f0+(Hash(q.x*311,q.t*173)-.5f)*.012f);
			const FVector Yd=FVector::CrossProduct(Nrm[i],Tng[i]);Pos[i]+=(Tng[i]*Shift[i].X+Yd*Shift[i].Y)*Ln;
		}
		VN.Reset();UV.Reset();Col.Reset();Tg.Reset();
		const float WetC=Lf.Wet,Fr=Lf.Frozen?1.f:0.f;
		for(int32 side=0;side<2;side++)for(int32 i=0;i<n;i++)
		{
			const FLv& q=V[Src[i]];const float Mr=FMath::Exp(-FMath::Square(q.x/.022f));const float th=.55f+1.1f*Mr*(1-q.t*.7f)*(side?1.f:.35f);const float sg=side?-1.f:1.f;
			VP.Add(Pos[i]+Nrm[i]*th*sg);VN.Add(Nrm[i]*sg);
			const float u=K.U0+(q.x+Shift[i].X+K.WMax*1.12f)/(K.WMax*2.24f)*.333f,v0=side?.10f:.55f,v=v0+(q.t+Shift[i].Y+.04f)/1.08f*.45f;UV.Add(FVector2D(u,1-v));
			float cr=0;{const float gx=q.gx,gy=q.gy;const int32 ix=(int32)gx,iy=(int32)gy;const float fx=gx-ix,fy=gy-iy;cr=FMath::Lerp(FMath::Lerp(Lf.Crease[iy*GX+ix],Lf.Crease[iy*GX+ix+1],fx),FMath::Lerp(Lf.Crease[(iy+1)*GX+ix],Lf.Crease[(iy+1)*GX+ix+1],fx),fy);}
			// creases are thin: break the node value up into fold lines
			cr*=.06f+Lf.Line[Src[i]]*1.2f;
			Col.Add(FLinearColor(FMath::Clamp(cr+(Edge[i]?.85f:0.f),0.f,1.f),WetC,Hash(Lf.Kind,Lf.Len),Fr));
			Tg.Add(FProcMeshTangent(Tng[i],side==0));
		}
		TArray<int32>& T2=O.I;T2.Reset();T2.Reserve(Tri.Num()*2);T2.Append(Tri);for(int32 i=0;i<Tri.Num();i+=3)T2.Append({Tri[i]+n,Tri[i+2]+n,Tri[i+1]+n});
		// rim between the two faces
		for(int32 q:Pc.Quads){const int32 r=q/(RC-1),c=q%(RC-1),a=r*RC+c;auto Rim=[&](bool Open,int32 v0,int32 v1){if(!Open)return;const int32 i=Map[v0],k=Map[v1];T2.Append({i,k,i+n,k,k+n,i+n});};
			Rim(r==0||!Has[q-(RC-1)],a+1,a);Rim(r==RR-2||!Has[q+(RC-1)],a+RC,a+RC+1);Rim(c==0||!Has[q-1],a,a+RC);Rim(c==RC-2||!Has[q+1],a+RC+1,a+1);}
	}
}

// ---- what the jelly is shaped like right now
void ACrisp::Shape()
{
	const auto& B=J->Body;Centre=J->Com();float Hx=0,Hz=0;for(float& r:Radius)r=0;const FQuat Qi=BodyQ().Inverse();
	for(int32 i=0;i<B.NS;i++){const FVector d=G2F(B.X[i])-Centre;Hx=FMath::Max(Hx,(float)d.Size2D());Hz=FMath::Max(Hz,(float)-d.Z);const FVector l=Qi.RotateVector(d);const float r=l.Size();if(r<1)continue;const int32 a=FMath::Clamp((int32)((FMath::Atan2(l.Y,l.X)/UE_TWO_PI+.5f)*12),0,11),b=FMath::Clamp((int32)((l.Z/r*.5f+.5f)*8),0,7);Radius[b*12+a]=FMath::Max(Radius[b*12+a],r);}
	Rh=Hx;Rv=Hz;
}
float ACrisp::SurfaceR(const FVector& l) const
{
	const float r=l.Size();if(r<.01f)return 50;const int32 a=FMath::Clamp((int32)((FMath::Atan2(l.Y,l.X)/UE_TWO_PI+.5f)*12),0,11),b=FMath::Clamp((int32)((l.Z/r*.5f+.5f)*8),0,7);const float v=Radius[b*12+a];return v>1?v:50*J->Size;
}
void ACrisp::Ground(FLeaf& Lf,int32 Count)
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(Crisp),false,this);if(J.IsValid())Q.AddIgnoredActor(J.Get());
	for(int32 k=0;k<Count;k++)
	{
		const int32 i=Lf.Cursor;Lf.Cursor=(Lf.Cursor+1)%NN;
		// ground under this node, taken from whichever piece still carries it
		const FPiece* Pc=nullptr;for(const auto& p:Lf.Pieces)if(!p.Gone&&p.Act[i]){Pc=&p;break;}if(!Pc)continue;const FVector X=Pc->X[i];
		if(!Pc->Stuck&&FVector2f::DistSquared(FVector2f(X.X,X.Y),Lf.Gp[i])<14*14)continue;Lf.Gp[i]=FVector2f(X.X,X.Y);
		FHitResult H;const float Top=Pc->Stuck?Centre.Z:X.Z+28;Lf.Gz[i]=GetWorld()->LineTraceSingleByChannel(H,FVector(X.X,X.Y,Top),FVector(X.X,X.Y,Top-420),ECC_GameTraceChannel1,Q)&&!H.bStartPenetrating?H.ImpactPoint.Z:(H.bStartPenetrating?Lf.Gz[i]:-1e5f);
	}
}

// ---- one leaf, one frame
void ACrisp::Sim(FLeaf& Lf,float Dt)
{
	const bool Wet=Lf.Wet>.45f;const FVector JV=J->Vel();const float Js=JV.Size(),Sz=J->Size;const bool Frost=J->Essence==EEssence::Frost,Honey=J->Essence==EEssence::Honey;
	bool Pressed=false;float Moved=0;const bool Heavy=Sz>=1.8f;
	Ground(Lf,9);
	const float h=Dt/2;FVector Mid=FVector::ZeroVector;int32 MidN=0;
	for(int32 p=0;p<Lf.Pieces.Num();p++)
	{
		FPiece& Pc=Lf.Pieces[p];if(Pc.Gone)continue;int32 Under=0,Touch=0;
		const float Slack=Wet?.25f:1.f;
		for(int32 sub=0;sub<2;sub++)
		{
			for(int32 i=0;i<NN;i++){if(!Pc.Act[i])continue;FVector v=(Pc.X[i]-Pc.Prev[i])*FMath::Exp(-(Wet?9.f:3.2f)*h);v=v.GetClampedToMaxSize(1100*h);Pc.Prev[i]=Pc.X[i];Pc.X[i]+=v+FVector(0,0,-(Wet?980.f:620.f))*h*h;}
			const FQuat Jq=Pc.Stuck?BodyQ():FQuat::Identity;
			for(int32 it=0;it<2;it++)
			{
				for(int32 k=0;k<Links.Num();k++){const FLink& c=Links[k];if(!Pc.Act[c.A]||!Pc.Act[c.B])continue;FVector d=Pc.X[c.B]-Pc.X[c.A];const float l=d.Size();if(l<.01f)continue;d*=(l-Lf.LinkRest[k])/l*.5f*c.K*.9f;Pc.X[c.A]+=d;Pc.X[c.B]-=d;}
				for(int32 b=0;b<Bends.Num();b++){const FBend& c=Bends[b];if(!Pc.Act[c.A]||!Pc.Act[c.B]||!Pc.Act[c.C])continue;const FVector n=Pc.Dir[c.B];const float e=FVector::DotProduct(Pc.X[c.B]-(Pc.X[c.A]+Pc.X[c.C])*.5f,n)-Pc.H0[b];const FVector d=n*(e/1.5f*c.K*Slack*(Pc.Stuck?.15f:1.f));Pc.X[c.B]-=d;Pc.X[c.A]+=d*.5f;Pc.X[c.C]+=d*.5f;}
				Under=0;Touch=0;
				for(int32 i=0;i<NN;i++)
				{
					if(!Pc.Act[i])continue;FVector& X=Pc.X[i];
					if(Pc.Stuck)
					{
						const FVector w=Jq.RotateVector(Pc.Dir[i]);const FVector T=Centre+w*(SurfaceR(Pc.Dir[i])+3.f+(i%3)*.5f);const float a=FMath::Clamp(Pc.StuckT*3.f,.08f,.9f);X=FMath::Lerp(X,T,a);
					}
					else
					{
						const FVector d=X-Centre;const float d2=d.X*d.X+d.Y*d.Y,R=Rh+4;
						if(d2<R*R&&d.Z<Rv*.8f)
						{
							// pressed: down to the body's underside, never through the floor, with a little grit so it creases
							const float Grit=Hash(i*7.3f,Lf.Len)*(Heavy?1.f:Wet?2.f:7.f);
							const float Under_=Centre.Z-Rv*FMath::Sqrt(1-d2/(R*R))+Grit;if(X.Z>Under_){const float g=Lf.Gz[i]+Skin+Grit*.6f;const float z=FMath::Max(Under_,g);const float push=X.Z-z;X.Z=z;const float l=FMath::Sqrt(d2)+.1f;X.X+=d.X/l*push*.10f;X.Y+=d.Y/l*push*.10f;Under++;
								// friction: the underside drags it along a little
								Pc.Prev[i]=FMath::Lerp(Pc.Prev[i],X-JV*h*.06f,.25f);}
						}
						if(d.SizeSquared()<FMath::Square(Rh+12))Touch++;
					}
					const float Fl=Lf.Gz[i]+Skin;if(X.Z<Fl&&X.Z>Fl-90){X.Z=Fl;Pc.Prev[i].X=FMath::Lerp(Pc.Prev[i].X,X.X,.5f);Pc.Prev[i].Y=FMath::Lerp(Pc.Prev[i].Y,X.Y,.5f);}
				}
			}
		}
		if(Pc.Stuck)Pc.StuckT+=Dt;
		// normals for next frame, plastic set, strain
		FVector PMid=FVector::ZeroVector;int32 Na=0;
		for(int32 i=0;i<NN;i++)
		{
			if(!Pc.Act[i])continue;const int32 x=i%GX,y=i/GX;const int32 xa=y*GX+FMath::Max(x-1,0),xb=y*GX+FMath::Min(x+1,GX-1),ya=FMath::Max(y-1,0)*GX+x,yb=FMath::Min(y+1,GY-1)*GX+x;
			const FVector n=FVector::CrossProduct(Pc.X[yb]-Pc.X[ya],Pc.X[xb]-Pc.X[xa]).GetSafeNormal();if(!n.IsNearlyZero())Pc.Dir[i]=Pc.Stuck?Pc.Dir[i]:(FVector::DotProduct(n,Pc.Dir[i])<-.2f?-n:n);
			Moved=FMath::Max(Moved,(float)FVector::DistSquared(Pc.X[i],Pc.Prev[i]));PMid+=Pc.X[i];Na++;
			if(Pc.X[i].ContainsNaN()){Nan++;Pc.X[i]=Pc.Prev[i]=Lf.Rest[i];}
		}
		if(Na){PMid/=Na;Mid+=PMid;MidN++;}
		if(Under>0&&!Pc.Stuck)
		{
			Pressed=true;
			if(!Wet&&!Frost&&Under>1)for(int32 b=0;b<Bends.Num();b++)
			{
				const FBend& c=Bends[b];if(!Pc.Act[c.A]||!Pc.Act[c.B]||!Pc.Act[c.C])continue;const float Span=FVector::Dist(Pc.X[c.A],Pc.X[c.C]);const float e=FVector::DotProduct(Pc.X[c.B]-(Pc.X[c.A]+Pc.X[c.C])*.5f,Pc.Dir[c.B])-Pc.H0[b];const float Yield=Span*.015f;
				if(FMath::Abs(e)>Yield){const float dh=(e-FMath::Sign(e)*Yield)*FMath::Min(1.f,Dt*(Heavy?30.f:11.f));Pc.H0[b]=FMath::Clamp(Pc.H0[b]+dh,-Span*.3f,Span*.3f);Lf.Crease[c.B]=FMath::Min(1.f,Lf.Crease[c.B]+FMath::Abs(dh)/FMath::Max(1.f,Span)*5.5f);}
			}
			// the drag the leaf gives back
			J->Body.Impulse(Gel::V3(-JV.X*.0012f,-JV.Y*.0012f,0));
		}
		// stretched past what dry tissue takes
		if(!Wet&&!Pc.Stuck&&Under>0)for(int32 k=0;k<Links.Num();k++){const FLink& c=Links[k];if(Pc.Act[c.A]&&Pc.Act[c.B]&&FVector::Dist(Pc.X[c.A],Pc.X[c.B])>Lf.LinkRest[k]*1.25f){if(!Lf.Over)Damage(Lf,p,(Pc.X[c.A]+Pc.X[c.B])*.5f,.1f);break;}}
		FPiece& Pn=Lf.Pieces[p]; // Damage may have grown the array
		if(Touch>0&&!Pn.Stuck)
		{
			if(Frost){Lf.Frozen=true;for(int32 t=0;t<Lf.Tears.Num();t++){const int32 Was=Lf.Pieces.Num();for(int32 q=0;q<Was&&Lf.Pieces.Num()<6;q++)Split(Lf,q,t);}Crackle(Mid/FMath::Max(1,MidN),1,true);for(int32 q=0;q<Lf.Pieces.Num();q++)Crumble(Lf,q,1);return;}
			if(Honey&&StuckCount()<6&&SoundBudget>0)Stick(Lf,p);
			else if(Wet&&StuckCount()<6&&Under>2)Stick(Lf,p);
		}
		FPiece& Pg=Lf.Pieces[p];
		// ground to crumbs under a rolling body
		if(Under>3&&!Wet&&!Pg.Stuck&&Js>90&&!Pg.Gone)
		{
			const bool Small=Pg.Quads.Num()<NQ/3;Pg.Grind+=Dt*Js/600*(Heavy?9.f:Small?1.6f:Lf.Pieces.Num()>1?.55f:0.f)*FMath::Clamp(Sz,.6f,3.f);
			if(Pg.Grind>1.f)Crumble(Lf,p,0);
		}
	}
	if(MidN)Lf.Mid=Mid/MidN;
	// a fresh pass over the leaf: one crack of damage, scaled by speed and weight
	if(Pressed&&!Lf.Over)
	{
		Lf.Over=true;const float Amt=(Wet?0.f:.2f+FMath::Min(Js,800.f)/3600.f)*(Sz<.8f?.55f:Heavy?3.f:1.f);
		for(int32 p=0;p<Lf.Pieces.Num();p++)if(!Lf.Pieces[p].Gone){Damage(Lf,p,J->Com()-FVector(0,0,Rv),Amt);break;}
		// whatever else happens, a pass leaves its mark: some curl crushed out, a few hard folds put in
		if(!Wet&&!Frost)for(auto& Pc:Lf.Pieces)if(!Pc.Gone)for(int32 b=0;b<Bends.Num();b++)
		{
			const FBend& c=Bends[b];if(!Pc.Act[c.B]||!Pc.Act[c.A]||!Pc.Act[c.C]||FVector::DistSquared2D(Pc.X[c.B],Centre)>FMath::Square(Rh*1.5f+20))continue;const float Span=FVector::Dist(Pc.X[c.A],Pc.X[c.C]);
			const float Was=Pc.H0[b],hh=Hash(c.B*3.7f+b,Lf.Len);Pc.H0[b]=Was*(Sz<.8f?.85f:.68f)+(hh>.55f?(hh-.775f)*.3f*Span:0.f);Lf.Crease[c.B]=FMath::Min(1.f,Lf.Crease[c.B]+FMath::Abs(Pc.H0[b]-Was)/FMath::Max(1.f,Span)*2.2f);
		}
		if(!Wet&&!Frost)Crackle(Lf.Mid,FMath::Clamp(Js/700+.25f,.25f,1.f),false);
		if(auto* G=AGoo::Get(GetWorld()))if(!Wet&&Js>150)G->Dust(Lf.Mid,FVector::UpVector,Js*.45f,4,18,FLinearColor(.36f,.23f,.10f));
	}
	else if(Pressed&&!Wet&&Js>120&&FMath::FRand()<Dt*Js/130)Crackle(Lf.Mid,FMath::Clamp(Js/1100,.12f,.6f),false);
	if(!Pressed&&FVector::Dist2D(Lf.Mid,Centre)>Rh+Lf.Len*.35f)Lf.Over=false;
	// largest lasting change of any hinge, as an angle
	float Bd=0;for(const auto& Pc:Lf.Pieces){if(Pc.Gone)continue;for(int32 b=0;b<Bends.Num();b++){const FBend& c=Bends[b];const float Half=FVector::Dist(Lf.Rest[c.A],Lf.Rest[c.C])*.5f;Bd=FMath::Max(Bd,(float)FMath::RadiansToDegrees(FMath::Abs(FMath::Atan2(Pc.H0[b],Half*.5f)-FMath::Atan2(Lf.H00[b],Half*.5f))));}}
	Lf.Bend=FMath::Max(Lf.Bend,Bd);
	Lf.Still=(Moved<.0025f&&!Pressed)?Lf.Still+Dt:0;
}

void ACrisp::Damage(FLeaf& Lf,int32 p,const FVector& At,float Amount)
{
	if(Amount<=0||Lf.Wet>.45f||!Lf.Pieces.IsValidIndex(p))return;
	// the weak line that passes nearest the blow takes it
	const FPiece& Pc=Lf.Pieces[p];int32 Near=0;float Best=1e18f;for(int32 i=0;i<NN;i++)if(Pc.Act[i]){const float d=FVector::DistSquared2D(Pc.X[i],At);if(d<Best){Best=d;Near=i;}}
	const FKind& K=Kinds[Lf.Kind];const float t=(float)(Near/GX)/(GY-1),x=(2.f*(Near%GX)/(GX-1)-1)*Env(K,t);
	TArray<TPair<float,int32>> Order;for(int32 i=0;i<Lf.Tears.Num();i++){const FTear& T=Lf.Tears[i];if(T.D<10)Order.Add({FMath::Abs(FVector2f::DotProduct(FVector2f(x,t)-T.At,T.Nv)),i});}Order.Sort([](const auto& a,const auto& b){return a.Key<b.Key;});
	if(!Order.Num())return;FTear& T=Lf.Tears[Order[0].Value];T.D+=Amount;
	if(T.D>=1.f&&Lf.Pieces.Num()<6)
	{
		const int32 Tn=Order[0].Value;bool Did=false;const int32 Was=Lf.Pieces.Num();for(int32 q=0;q<Was&&Lf.Pieces.Num()<6&&!Did;q++)Did=Split(Lf,q,Tn);T.D=10;
		if(Did){Torn++;Crackle(At,1,false);if(auto* G=AGoo::Get(GetWorld()))G->Dust(At,FVector::UpVector,260,7,15,FLinearColor(.42f,.28f,.12f));}
	}
}
bool ACrisp::Split(FLeaf& Lf,int32 p,int32 Tn)
{
	if(!Lf.Pieces.IsValidIndex(p)||Lf.Pieces[p].Gone||Lf.Pieces.Num()>=6)return false;const auto& V=Verts(Lf.Kind);const FTear T=Lf.Tears[Tn];
	TArray<int32> A,B;for(int32 q:Lf.Pieces[p].Quads){const int32 r=q/(RC-1),c=q%(RC-1),a=r*RC+c;const float x=(V[a].x+V[a+1].x+V[a+RC].x+V[a+RC+1].x)*.25f,t=(V[a].t+V[a+RC].t)*.5f;const float f=FVector2f::DotProduct(FVector2f(x,t)-T.At,T.Nv)+.045f*(Noise(x*19,t*19)-.5f)+.02f*(Noise(x*60,t*60)-.5f);(f>0?A:B).Add(q);}
	if(A.Num()<14||B.Num()<14)return false;
	FPiece Nw=Lf.Pieces[p];Lf.Pieces[p].Quads=A;Nw.Quads=B;Activate(Lf.Pieces[p]);Activate(Nw);
	// the two halves spring apart a little
	const FVector Ca=Lf.Mid;FVector Ma=FVector::ZeroVector,Mb=FVector::ZeroVector;int32 na=0,nb=0;for(int32 i=0;i<NN;i++){if(Lf.Pieces[p].Act[i]){Ma+=Lf.Pieces[p].X[i];na++;}if(Nw.Act[i]){Mb+=Nw.X[i];nb++;}}
	const FVector d=(Mb/FMath::Max(1,nb)-Ma/FMath::Max(1,na)).GetSafeNormal2D();for(int32 i=0;i<NN;i++){Lf.Pieces[p].Prev[i]+=d*.9f-FVector(0,0,.6f);Nw.Prev[i]-=d*.9f+FVector(0,0,.9f);}
	Lf.Pieces.Add(MoveTemp(Nw));Lf.Built=false;Lf.Awake=true;Lf.Still=0;return true;
}
void ACrisp::Activate(FPiece& Pc)
{
	Pc.Act.Init(false,NN);for(int32 q:Pc.Quads){const int32 r=q/(RC-1),c=q%(RC-1);const float t=(r+.5f)/(RR-1),u=(c+.5f)/(RC-1)*2-1;const int32 gy=FMath::Clamp((int32)(t*(GY-1)),0,GY-2),gx=FMath::Clamp((int32)((u+1)*.5f*(GX-1)),0,GX-2);
		for(int32 y=FMath::Max(0,gy);y<=FMath::Min(GY-1,gy+1);y++)for(int32 x=FMath::Max(0,gx);x<=FMath::Min(GX-1,gx+1);x++)Pc.Act[y*GX+x]=true;}
}
void ACrisp::Crumble(FLeaf& Lf,int32 p,float Frosty)
{
	if(!Lf.Pieces.IsValidIndex(p)||Lf.Pieces[p].Gone)return;FPiece& Pc=Lf.Pieces[p];Pc.Gone=true;Pc.Stuck=false;
	const int32 n=FMath::Clamp(Pc.Quads.Num()/7,12,60);FVector At=FVector::ZeroVector;int32 na=0;
	for(int32 k=0;k<n;k++)
	{
		int32 i=FMath::RandHelper(NN),j=0;while(!Pc.Act[i]&&j++<60)i=FMath::RandHelper(NN);
		FChip c;c.P=Pc.X[i]+FVector(FMath::FRandRange(-14.f,14.f),FMath::FRandRange(-14.f,14.f),3);c.V=(c.P-Centre).GetSafeNormal2D()*FMath::FRandRange(20.f,Frosty>0?420.f:150.f)+FVector(0,0,FMath::FRandRange(30.f,Frosty>0?330.f:160.f));c.W=FMath::VRand()*FMath::FRandRange(4.f,18.f);c.Q=FQuat(FMath::VRand(),FMath::FRandRange(0,6.f));c.S=FMath::FRandRange(.028f,.085f);
		if(C.Num()<600){C.Add(c);Chips->AddInstance(FTransform(c.Q,c.P,FVector(c.S)),true);}else{C[NextChip]=c;Chips->UpdateInstanceTransform(NextChip,FTransform(c.Q,c.P,FVector(c.S)),true,false,true);NextChip=(NextChip+1)%600;}
		At+=c.P;na++;Flakes++;
	}
	At/=FMath::Max(1,na);Lf.Built=false;Lf.Awake=true;Crackle(At,1,false);
	if(auto* G=AGoo::Get(GetWorld()))G->Dust(At,FVector::UpVector,320,10,20,Frosty>0?FLinearColor(.75f,.85f,.95f):FLinearColor(.40f,.26f,.11f));
}
void ACrisp::Stick(FLeaf& Lf,int32 p)
{
	FPiece& Pc=Lf.Pieces[p];if(Pc.Stuck||Pc.Gone||ClenchT>0)return;const FQuat Qi=BodyQ().Inverse();
	FVector Mid=FVector::ZeroVector;int32 n=0;for(int32 i=0;i<NN;i++)if(Pc.Act[i]){Mid+=Pc.X[i];n++;}Mid/=FMath::Max(1,n);
	FVector c0=(Mid-Centre).GetSafeNormal();if(c0.Z<-.55f){c0.Z=-.55f;c0.Normalize();}
	// laid on the body like a wet leaf on a window: distance across the leaf becomes angle round the ball
	const float R=50*J->Size+4;
	for(int32 i=0;i<NN;i++){FVector o=Pc.X[i]-Mid;o-=c0*FVector::DotProduct(o,c0);const float l=o.Size();const float a=FMath::Min(l/R,2.5f);const FVector d=l>.1f?c0*FMath::Cos(a)+o/l*FMath::Sin(a):c0;Pc.Dir[i]=Qi.RotateVector(d.GetSafeNormal());}
	Pc.Stuck=true;Pc.StuckT=0;Lf.Awake=true;UGSound(this,"leaf_brush",Mid,.45f,J->Essence==EEssence::Honey?.75f:.6f);
}
void ACrisp::Peel(float Power,bool bHoneyToo)
{
	for(auto& Lf:Leaves)for(auto& Pc:Lf->Pieces)
	{
		if(!Pc.Stuck||Pc.StuckT<.25f)continue;if(!bHoneyToo&&J->Essence==EEssence::Honey)continue;Pc.Stuck=false;Lf->Still=0;Lf->Awake=true;Lf->Over=true;const float dt=1.f/120;
		const FQuat Q=BodyQ();for(int32 i=0;i<NN;i++){const FVector d=Q.RotateVector(Pc.Dir[i]);Pc.Prev[i]=Pc.X[i]-(d*Power+FVector(0,0,Power*.4f))*dt;Pc.Dir[i]=d.Z<0?-d:d;}
		UGSound(this,"peel",Pc.X[NN/2],.5f);
	}
	ClenchT=FMath::Max(ClenchT,2.5f);
}
void ACrisp::Crackle(const FVector& At,float Vol,bool bFrost)
{
	if(SoundBudget<1)return;SoundBudget-=1;Crackles++;
	if(bFrost)UGSound(this,"frost_clink",At,Vol,1.25f);
	UGSound(this,"leaf_crackle",At,Vol);
}
void ACrisp::OnJelly(const FJellyEvent& E)
{
	if(E.Kind==FJellyEvent::Jump||E.Kind==FJellyEvent::Launch){Peel(150+E.Power*.12f,false);return;}
	if(E.Kind!=FJellyEvent::Splat||E.Power<150)return;
	for(auto& Lf:Leaves){if(FVector::Dist(Lf->Mid,E.P)>Lf->Len*.5f+60*J->Size)continue;Lf->Awake=true;Lf->Still=0;
		if(Lf->Wet>.45f)continue;for(int32 p=0;p<Lf->Pieces.Num();p++)if(!Lf->Pieces[p].Gone){Damage(*Lf,p,E.P,E.Power/1100.f);break;}Crackle(E.P,1,false);}
}

void ACrisp::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid()||!J->Body.NS){J=nullptr;return;}J->OnEvent.AddWeakLambda(this,[this](const FJellyEvent& E){OnJelly(E);});}
	const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,1/30.f);if(Dt<=0)return;SoundBudget=FMath::Min(12.f,SoundBudget+Dt*12);if(SoundBudget>3)SoundBudget=3;
	const FVector Cj=J->Com();const float Sz=J->Size;
	// nothing near and nothing moving: nothing to do
	TArray<TPair<float,int32>> Near;for(int32 i=0;i<Leaves.Num();i++){FLeaf& Lf=*Leaves[i];bool Stuck=false,Any=false;for(const auto& p:Lf.Pieces){Stuck|=p.Stuck;Any|=!p.Gone;}if(!Any){if(!Lf.Built)Draw(Lf);Lf.Awake=false;continue;}
		const float d=Stuck?0:FVector::Dist(Lf.Mid,Cj)-Lf.Len*.5f-60*Sz;if(d<10){Lf.Awake=true;Lf.Still=0;}if(Lf.Awake)Near.Add({d,i});
		else if(FVector::DistSquared(Lf.Mid,Cj)<1.2e6f){Lf.WetT-=Dt;if(Lf.WetT<=0){Lf.WetT=.5f;if(auto* W=AWet::Get(GetWorld())){const float w=FMath::Clamp((W->At(Lf.Mid)-.16f)*3.f,0.f,1.f);if(FMath::Abs(w-Lf.Wet)>.08f){Lf.Wet=w;Draw(Lf);}}}}}
	if(Near.Num()){Shape();if(J->In.Clench){if(!WasClench)Peel(260,true);ClenchT=FMath::Max(ClenchT,.5f);}WasClench=J->In.Clench;}
	ClenchT=FMath::Max(0.f,ClenchT-Dt);
	Near.Sort([](const auto& a,const auto& b){return a.Key<b.Key;});AwakeN=0;
	TArray<FLeaf*> Todo;
	for(const auto& e:Near)
	{
		if(AwakeN>=8)break;FLeaf& Lf=*Leaves[e.Value];AwakeN++;
		Lf.WetT-=Dt;if(Lf.WetT<=0){Lf.WetT=.25f;if(auto* W=AWet::Get(GetWorld())){float w=0;for(int32 i=2;i<NN;i+=9)w=FMath::Max(w,W->At(Lf.Pieces[0].X[i]));Lf.Wet=FMath::Max(FMath::Clamp((w-.16f)*3.f,0.f,1.f),Lf.Wet-.02f);}}
		const double a=FPlatformTime::Seconds();Sim(Lf,Dt);SimMs+=(FPlatformTime::Seconds()-a)*1000;
		// draw only what has visibly changed since it was last drawn
		float Sum=0;for(const auto& Pc:Lf.Pieces)if(!Pc.Gone)for(int32 i=0;i<NN;i+=2)if(Pc.Act[i])Sum=FMath::Max(Sum,(float)FVector::DistSquared(Pc.X[i],Lf.Drawn[i]));
		const bool Turn=AwakeN<=3||((AwakeN+GFrameCounter)&1)==0;
		if(!Lf.Built||(Sum>.2f&&Turn)){for(const auto& Pc:Lf.Pieces)if(!Pc.Gone)for(int32 i=0;i<NN;i++)if(Pc.Act[i])Lf.Drawn[i]=Pc.X[i];Todo.Add(&Lf);}
		if(Lf.Still>.35f){Lf.Awake=false;for(auto& Pc:Lf.Pieces)for(int32 i=0;i<NN;i++)Pc.Prev[i]=Pc.X[i];}
	}
	const double b=FPlatformTime::Seconds();for(int32 k=0;k<3;k++)Verts(k);ParallelFor(Todo.Num(),[&](int32 i){Shell(*Todo[i]);},Todo.Num()<2);DrawMs+=(FPlatformTime::Seconds()-b)*1000;const double u=FPlatformTime::Seconds();for(FLeaf* Lf:Todo)Upload(*Lf);UpMs+=(FPlatformTime::Seconds()-u)*1000;
	// crumbs
	FCollisionQueryParams Q(SCENE_QUERY_STAT(Crisp),false,this);Q.AddIgnoredActor(J.Get());const FVector JV=J->Vel();
	for(int32 i=0;i<C.Num();i++)
	{
		FChip& c=C[i];const float dj=FVector::DistSquared(c.P,Cj);if(!c.Live){if(dj<FMath::Square(55*Sz)&&JV.SizeSquared()>1e4f){c.Live=true;c.Age=0;c.V=JV*.35f+FVector(FMath::FRandRange(-60.f,60.f),FMath::FRandRange(-60.f,60.f),FMath::FRandRange(20.f,120.f));}else continue;}
		c.Age+=Dt;c.V.Z-=700*Dt;c.V*=FMath::Exp(-1.8f*Dt);FVector Nx=c.P+c.V*Dt;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,c.P+FVector(0,0,3),Nx-FVector(0,0,2),ECC_GameTraceChannel1,Q)){Nx=H.ImpactPoint+H.ImpactNormal*1.6f;c.V*=.25f;c.W*=.3f;c.V.Z=0;if(c.Age>.7f){c.Live=false;c.Q=FQuat(FVector::UpVector,i*2.4f)*FQuat(FVector::ForwardVector,(i%5-2)*.2f);}}
		if(c.Age>5||Nx.Z<-4000)c.Live=false;c.P=Nx;if(c.W.SizeSquared()>.01f)c.Q=(FQuat(c.W.GetSafeNormal(),c.W.Size()*Dt)*c.Q).GetNormalized();Chips->UpdateInstanceTransform(i,FTransform(c.Q,c.P,FVector(c.S)),true,false,true);
	}
	Ms=(FPlatformTime::Seconds()-t0)*1000;MsSum+=Ms;MsN++;
}
float ACrisp::MaxBend() const{float m=0;for(const auto& l:Leaves)m=FMath::Max(m,l->Bend);return m;}
int32 ACrisp::MaxPieces() const{int32 m=0;for(const auto& l:Leaves)m=FMath::Max(m,l->Pieces.Num());return m;}
int32 ACrisp::StuckCount() const{int32 n=0;for(const auto& l:Leaves){for(const auto& p:l->Pieces)if(p.Stuck&&!p.Gone){n++;break;}}return n;}
int32 ACrisp::StuckKind(bool bWet) const{int32 n=0;for(const auto& l:Leaves)if((l->Wet>.45f)==bWet)for(const auto& p:l->Pieces)if(p.Stuck&&!p.Gone){n++;break;}return n;}

// ---- bot words and readings
namespace Crs
{
	ACrisp* Cr(const UWorld* W){ACrisp* A=ACrisp::Get(W);if(!A)A=const_cast<UWorld*>(W)->SpawnActor<ACrisp>();return A;}
	float F(const TArray<FString>& A,int32 i,float d=0){return A.IsValidIndex(i)?FCString::Atof(*A[i]):d;}
	// scene setting: put a fresh leaf somewhere, or take them all away
	FBotWord W1(TEXT("leafspawn"),[](UWorld* W,const TArray<FString>& A){Cr(W)->Add(FTransform(FRotator(0,F(A,3),0),FVector(F(A,0),F(A,1),F(A,2)),FVector(F(A,4,.9f))));});
	FBotWord W2(TEXT("leafclear"),[](UWorld* W,const TArray<FString>&){Cr(W)->Clear();});
	FBotWord W3(TEXT("leafwet"),[](UWorld* W,const TArray<FString>& A){if(auto* Wt=AWet::Get(W))Wt->Add(FVector(F(A,0),F(A,1),F(A,2)),F(A,3,200),1);});
	FBotWord W4(TEXT("leafdump"),[](UWorld* W,const TArray<FString>&){ACrisp* C=Cr(W);for(int32 i=0;i<C->Leaves.Num();i++){const auto& l=*C->Leaves[i];if(l.Bend<.5f&&l.Pieces.Num()<2&&i>8)continue;UE_LOG(LogUG,Display,TEXT("bot: ok   leaf %d at %s len %.0f bend %.1f pieces %d wet %.2f awake %d"),i,*l.Mid.ToCompactString(),l.Len,l.Bend,l.Pieces.Num(),l.Wet,l.Awake);}
		UE_LOG(LogUG,Display,TEXT("bot: ok   total sim %.1f ms shell %.1f upload %.1f"),C->SimMs,C->DrawMs,C->UpMs);UE_LOG(LogUG,Display,TEXT("bot: ok   leaves=%d torn=%d flakes=%d crackles=%d nan=%d avg %.3f ms over %d frames"),C->Leaves.Num(),C->Torn,C->Flakes,C->Crackles,C->Nan,C->MsN?C->MsSum/C->MsN:0.f,C->MsN);});
	FBotWord W5(TEXT("leafms"),[](UWorld* W,const TArray<FString>&){ACrisp* C=Cr(W);C->MsSum=0;C->MsN=0;C->SimMs=C->DrawMs=C->UpMs=0;});
	FBotRead R1(TEXT("leafbend"),[](const UWorld* W){return (double)Cr(W)->MaxBend();});
	FBotRead R2(TEXT("leafpieces"),[](const UWorld* W){return (double)Cr(W)->MaxPieces();});
	FBotRead R3(TEXT("leafflakes"),[](const UWorld* W){return (double)Cr(W)->Flakes;});
	FBotRead R4(TEXT("leafcoat"),[](const UWorld* W){return (double)ACrisp::Coat(W);});
	FBotRead R5(TEXT("leafwetcoat"),[](const UWorld* W){return (double)Cr(W)->StuckKind(true);});
	FBotRead R6(TEXT("leafms"),[](const UWorld* W){ACrisp* C=Cr(W);return (double)(C->MsN?C->MsSum/C->MsN:0);});
	FBotRead R7(TEXT("leafsane"),[](const UWorld* W){return (double)(Cr(W)->Nan?0:1);});
	FBotRead R8(TEXT("leaftorn"),[](const UWorld* W){return (double)Cr(W)->Torn;});
}
