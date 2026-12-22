#include "Touch.h"
#include "Jelly.h"
#include "Goo.h"
#include "Wet.h"
#include "Living.h"
#include "Sound_.h"
#include "Bot.h"
#include "Underglass.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

namespace Tch
{
	constexpr float Cell=500;
	// the way a player goes: waking place, the can, the bridge, the terrace and bell, the underworks, the beetle, the fountain
	const FVector Path[]={{-2700,100,0},{-900,0,0},{300,200,0},{1500,550,0},{1800,550,620},{2900,0,0},{3900,-200,0},{4850,0,520},{5550,0,1080},{6250,0,1080},{7650,0,2200},{3000,0,-1800},{-600,0,-1800},{-2600,-200,-2800},{-4100,-350,-2800},{-4350,1500,-2800},{-6200,0,-2800}};
	FString Stuff(const FString& M)
	{
		auto Has=[&](const TCHAR* k){return M.Contains(k);};
		if(Has(TEXT("glass")))return "glass";if(Has(TEXT("iron"))||Has(TEXT("brass"))||Has(TEXT("copper"))||Has(TEXT("steel"))||Has(TEXT("watch")))return "metal";
		if(Has(TEXT("stone"))||Has(TEXT("brick"))||Has(TEXT("floor_tile"))||Has(TEXT("salt")))return "stone";if(Has(TEXT("terracotta"))||Has(TEXT("ceramic")))return "clay";
		if(Has(TEXT("soil")))return "soil";if(Has(TEXT("flora"))||Has(TEXT("moss"))||Has(TEXT("honey"))||Has(TEXT("feather")))return "leaf";if(Has(TEXT("paper"))||Has(TEXT("packet"))||Has(TEXT("matchbox"))||Has(TEXT("book")))return "paper";
		if(Has(TEXT("creature")))return "shell";return "wood";
	}
	UTouch::EAct ActFor(const FString& N,bool bSolid)
	{
		using E=UTouch::EAct;auto Has=[&](const TCHAR* k){return N.Contains(k);};
		if(Has(TEXT("Feather")))return E::Flutter;if(Has(TEXT("Chrysalis")))return E::Dangle;if(Has(TEXT("PaperBoat")))return E::Fold;
		if(Has(TEXT("CicadaShell"))||Has(TEXT("Shed"))||Has(TEXT("SaltSpill")))return E::Crunch;
		if(Has(TEXT("SoilHeap"))||Has(TEXT("SoilPot")))return E::Clods;if(Has(TEXT("MossCushion"))||Has(TEXT("Puffball")))return E::Squash;
		if(Has(TEXT("Grass"))||Has(TEXT("Fern"))||Has(TEXT("Clover"))||Has(TEXT("Ivy"))||Has(TEXT("Broadleaf"))||Has(TEXT("Twig"))||Has(TEXT("Seed"))&&!bSolid)return E::Sway;
		if(Has(TEXT("Glass"))||Has(TEXT("Spectacles"))||Has(TEXT("Candle"))||Has(TEXT("Honeycomb"))||Has(TEXT("Pipe"))||Has(TEXT("Valve"))||Has(TEXT("Fountain"))||Has(TEXT("Column"))||Has(TEXT("PlantStand")))return E::Ring;
		return E::Voice;
	}
}
using namespace Tch;

bool UTouch::ShouldCreateSubsystem(UObject* O) const{const UWorld* W=Cast<UWorld>(O);return W&&W->IsGameWorld()&&Super::ShouldCreateSubsystem(O);}
void UTouch::OnWorldBeginPlay(UWorld& W){Super::OnWorldBeginPlay(W);}
float UTouch::PathDist(const FVector& P) const
{
	float Best=1e18f;for(int32 i=1;i<UE_ARRAY_COUNT(Path);i++)Best=FMath::Min(Best,(float)FMath::PointDistToSegmentSquared(P,Path[i-1],Path[i]));return FMath::Sqrt(Best);
}
void UTouch::Build()
{
	bBuilt=true;UWorld* W=GetWorld();
	for(TActorIterator<AActor> It(W);It;++It)
	{
		AActor* A=*It;const FString Class=A->GetClass()->GetName();if(Cast<APawn>(A)||Class=="Litter"||Class=="Crisp"||Class=="Goo"||Class=="Wet")continue;
		TArray<UStaticMeshComponent*> Cs;A->GetComponents(Cs);
		for(UStaticMeshComponent* C:Cs)
		{
			UStaticMesh* M=C->GetStaticMesh();if(!M||!M->GetPathName().StartsWith("/Game/Mesh/"))continue;const UMaterialInterface* Mt=C->GetMaterial(0);
			const bool Solid=C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision&&C->GetCollisionResponseToChannel(ECC_GameTraceChannel1)==ECR_Block;
			auto Add=[&](int32 Index,const FTransform& T)
			{
				FItem I;I.Comp=C;I.Index=Index;I.Name=M->GetName();I.Stuff=Stuff(Mt?Mt->GetName():I.Name);I.Class=Class;I.bSolid=Solid;I.Home=I.Now=T;I.Box=M->GetBounds().GetBox().TransformBy(T);
				// only plain scenery takes a new behaviour: the living classes already move themselves
				const bool Plain=Class=="UGInstances"||Class=="StaticMeshActor";I.Act=Plain?ActFor(I.Name,Solid):EAct::Voice;
				const int32 K=Items.Add(I);ByComp.FindOrAdd(C).Add(K);
				File(Grid,Items[K].Box,K);if(!Solid)File(Soft,Items[K].Box,K);
			};
			if(auto* Ism=Cast<UInstancedStaticMeshComponent>(C)){for(int32 i=0;i<Ism->GetInstanceCount();i++){FTransform T;Ism->GetInstanceTransform(i,T,true);Add(i,T);}}else Add(-1,C->GetComponentTransform());
			if(M->GetName()=="SM_TwineBall"){Ball=C;BallAt=C->GetComponentLocation();}
		}
	}
	FActorSpawnParameters Sp;AActor* H=W->SpawnActor<AActor>(Sp);Host=H;auto* Root=NewObject<USceneComponent>(H);H->SetRootComponent(Root);Root->RegisterComponent();
	auto Mk=[&](const TCHAR* Mesh,const TCHAR* Mat){auto* I=NewObject<UInstancedStaticMeshComponent>(H);I->SetupAttachment(Root);I->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));if(auto* M=LoadObject<UMaterialInterface>(nullptr,Mat))I->SetMaterial(0,M);I->SetCollisionEnabled(ECollisionEnabled::NoCollision);I->SetUsingAbsoluteLocation(true);I->RegisterComponent();return I;};
	Crumbs=Mk(TEXT("/Game/Mesh/SM_Pebble_A.SM_Pebble_A"),TEXT("/Game/Mat/MI_soil.MI_soil"));Twine=Mk(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),TEXT("/Game/Mat/MI_twine.MI_twine"));
	// the lenses gather the sun into two small fierce spots on whatever lies under the spectacles
	FVector Sun(0,.5f,.8f);for(TActorIterator<ADirectionalLight> It(W);It;++It){Sun=-It->GetActorForwardVector();break;}
	for(int32 i=0,n=Items.Num();i<n;i++)if(Items[i].Name=="SM_Spectacles")
	{
		const FItem& S=Items[i];const FVector C=S.Box.GetCenter(),Side=S.Home.GetRotation().GetRightVector()*S.Box.GetExtent().Size2D()*.45f;
		for(int32 k=-1;k<=1;k+=2){const FVector From=C+Side*k+FVector(0,0,40);FHitResult Ht;FCollisionQueryParams Q;Q.AddIgnoredComponent(S.Comp.Get());const FVector Down=From-Sun*260;FVector At=W->LineTraceSingleByChannel(Ht,From,Down,ECC_GameTraceChannel1,Q)?Ht.ImpactPoint:FVector(Down.X,Down.Y,S.Box.Min.Z);
			auto* L=NewObject<UPointLightComponent>(H);L->SetupAttachment(Root);L->SetUsingAbsoluteLocation(true);L->SetWorldLocation(At+FVector(0,0,9));L->SetAttenuationRadius(70);L->SetIntensity(5000);L->SetLightColor(FLinearColor(1.f,.72f,.32f));L->SetCastShadows(false);L->RegisterComponent();Spots.Add(At);SpotLights.Add(L);}
	}
	UE_LOG(LogUG,Display,TEXT("touch: %d things answer"),Items.Num());
}
void UTouch::File(TMap<FIntPoint,TArray<int32>>& M,const FBox& B,int32 K)
{
	for(int32 x=FMath::FloorToInt(B.Min.X/Cell);x<=FMath::FloorToInt(B.Max.X/Cell);x++)for(int32 y=FMath::FloorToInt(B.Min.Y/Cell);y<=FMath::FloorToInt(B.Max.Y/Cell);y++)M.FindOrAdd(FIntPoint(x,y)).AddUnique(K);
}
FTransform UTouch::Read(const FItem& It) const
{
	FTransform T=It.Now;if(auto* C=It.Comp.Get()){if(auto* I=Cast<UInstancedStaticMeshComponent>(C))I->GetInstanceTransform(It.Index,T,true);else T=C->GetComponentTransform();}return T;
}
void UTouch::Write(FItem& It,const FTransform& T)
{
	auto* C=It.Comp.Get();if(!C)return;It.Now=T;if(C->Mobility!=EComponentMobility::Movable)C->SetMobility(EComponentMobility::Movable);
	if(auto* I=Cast<UInstancedStaticMeshComponent>(C))I->UpdateInstanceTransform(It.Index,T,true,true,true);else C->SetWorldTransform(T);
}
void UTouch::Voice(FItem& It,const FVector& At,float Power)
{
	if(Sound<1||It.Ready>Clock||Power<.06f)return;Sound-=1;It.Ready=Clock+.22f;It.Says++;
	const float Small=FMath::Clamp(90.f/FMath::Max(20.f,(float)It.Box.GetExtent().Size()),.0f,1.f);const float Pitch=.8f+Small*.7f;const float Vol=FMath::Clamp(Power,.08f,1.f);
	if(It.Stuff=="leaf"||It.Stuff=="shell")UGSound(this,"leaf_brush",At,Vol*.8f,It.Stuff=="shell"?1.6f:1.f);
	else if(It.Stuff=="soil"){UGSound(this,"thud_clay",At,Vol*.5f,.55f);UGSound(this,"leaf_brush",At,Vol*.6f,.6f);}
	else if(It.Stuff=="paper")UGSound(this,"thud_wood",At,Vol*.6f,Pitch*1.5f);
	else if(It.Stuff=="stone")UGSound(this,"thud_clay",At,Vol*.8f,Pitch*.72f);
	else UGSound(this,*FString::Printf(TEXT("thud_%s"),*It.Stuff),At,Vol*.8f,Pitch);
}
void UTouch::Crumble(const FVector& At,int32 Count,float Scale,const FVector& Push)
{
	if(!Crumbs.IsValid())return;
	for(int32 k=0;k<Count;k++)
	{
		FBit b;b.P=At+FVector(FMath::FRandRange(-22.f,22.f),FMath::FRandRange(-22.f,22.f),4);b.V=Push*FMath::FRandRange(.1f,.5f)+FVector(FMath::FRandRange(-120.f,120.f),FMath::FRandRange(-120.f,120.f),FMath::FRandRange(60.f,260.f));b.S=Scale*FMath::FRandRange(.5f,1.4f);b.Q=FQuat(FMath::VRand(),FMath::FRandRange(0.f,6.f));b.Ism=0;
		if(Bits.Num()<220){b.Ism=Bits.Num();Bits.Add(b);Crumbs->AddInstance(FTransform(b.Q,b.P,FVector(b.S)),true);}else{b.Ism=NextBit;Bits[NextBit]=b;NextBit=(NextBit+1)%220;}
	}
}
// the jelly has just come up against something
void UTouch::Meet(FItem& It,const FVector& At,float Speed)
{
	if(bOff)return;const float Power=Speed/650.f;const FVector V=J->Vel();const float Sz=J->Size;AGoo* G=AGoo::Get(GetWorld());
	if(!It.bActive&&It.Act!=EAct::Voice){It.bActive=true;It.Still=0;Active.Add((int32)(&It-Items.GetData()));}It.Still=0;
	switch(It.Act)
	{
	case EAct::Sway:It.AV+=FVector2D(V.X,V.Y)*.0024f*FMath::Clamp(Sz,.6f,2.5f);Voice(It,At,Power*.7f);break;
	case EAct::Squash:It.DV-=FMath::Min(3.f,.4f+Speed/400.f)*FMath::Clamp(Sz,.6f,2.f);Voice(It,At,Power*.6f);
		if(auto* W=AWet::Get(GetWorld()))if(G&&W->At(At)>.2f&&Speed>60)G->Burst(At,FVector::UpVector,Speed*.5f+140,10,.5f,2.2f,V*.2f);
		if(G&&It.Name.Contains("Puffball")&&Speed>150)G->Dust(It.Box.GetCenter(),FVector::UpVector,420,18,34,FLinearColor(.5f,.42f,.3f));break;
	case EAct::Clods:if(Speed>90){Crumble(At,FMath::Clamp((int32)(Speed/90*Sz),2,14),.09f,V);if(G)G->Dust(At,FVector::UpVector,Speed*.6f,7,22,FLinearColor(.16f,.10f,.05f));It.Says++;}Voice(It,At,Power);break;
	case EAct::Ring:It.AV+=FVector2D(V.X,V.Y)*.00012f/FMath::Max(1.f,(float)It.Box.GetExtent().Size()/150);Voice(It,At,Power+.1f);
		if(It.Stuff=="glass"&&G&&Speed>40){G->Stain(At,(J->Com()-At).GetSafeNormal(),22*Sz,14);if(Sound>=1){Sound-=1;UGSound(this,"frost_clink",At,FMath::Clamp(Power,.15f,.8f),.55f);}}break;
	case EAct::Flutter:It.V+=V*.55f+(It.Box.GetCenter()-J->Com()).GetSafeNormal()*80+FVector(0,0,90+Speed*.45f);It.W+=FMath::VRand()*(1+Speed/220);Voice(It,At,Power*.5f+.1f);break;
	case EAct::Dangle:It.AV+=FVector2D(V.X,V.Y)*.006f+FVector2D(FMath::FRandRange(-.2f,.2f),FMath::FRandRange(-.2f,.2f));Voice(It,At,Power*.5f+.1f);break;
	case EAct::Fold:It.Set=FMath::Min(.72f,It.Set+Speed/1400.f*FMath::Clamp(Sz,.6f,3.f));It.AV+=FVector2D(V.X,V.Y)*.0014f;It.V+=FVector(V.X,V.Y,0)*.12f*Sz;Voice(It,At,Power+.1f);break;
	case EAct::Crunch:if(Speed>100||Sz>1.6f){It.bHidden=true;if(auto* C=It.Comp.Get()){C->SetCollisionEnabled(ECollisionEnabled::NoCollision);}FTransform T=It.Home;T.SetScale3D(T.GetScale3D()*FVector(1.15f,1.15f,.08f));Write(It,T);Crumble(It.Box.GetCenter(),16,.05f,V);if(G)G->Dust(It.Box.GetCenter(),FVector::UpVector,300,9,16,FLinearColor(.45f,.32f,.15f));UGSound(this,"leaf_brush",At,1,2.3f);It.Says++;}else Voice(It,At,Power);break;
	default:Voice(It,At,Power);break;
	}
}
void UTouch::Act(int32 Idx,float Dt)
{
	FItem& It=Items[Idx];if(It.bHidden){It.bActive=false;return;}const FVector Cn=It.Box.GetCenter(),E=It.Box.GetExtent();const FVector Base(It.Home.GetLocation().X,It.Home.GetLocation().Y,It.Box.Min.Z);
	const bool Near=It.Stamp==Frame;FTransform T=It.Home;bool Rest=false;
	auto Spring=[&](float K,float C,float Max){It.AV+=(-It.A*K-It.AV*C)*Dt;It.A+=It.AV*Dt;It.A=It.A.ClampAxes(-Max,Max);};
	auto Lean=[&](const FVector& Pivot){const float a=It.A.Size();if(a<1e-5f)return;const FQuat Q(FVector(-It.A.Y,It.A.X,0).GetSafeNormal(),a);T.SetLocation(Pivot+Q.RotateVector(T.GetLocation()-Pivot));T.SetRotation(Q*T.GetRotation());};
	switch(It.Act)
	{
	case EAct::Sway:
		if(Near){const FVector d=Cn-J->Com();It.AV+=FVector2D(d.GetSafeNormal2D())*Dt*7;}Spring(48,3.4f,.6f);Lean(Base);Rest=It.A.Size()<.004f&&It.AV.Size()<.02f;break;
	case EAct::Ring:
		Spring(2600,9,.05f);Lean(Base);Rest=It.A.Size()<.0004f&&It.AV.Size()<.01f;break;
	case EAct::Squash:
	{
		// pressed while the body sits on it, and it keeps a little of the dent for a while
		const float Press=Near?FMath::Clamp(.45f*J->Size,0.f,.6f):0;It.Set=FMath::Max(It.Set-Dt*.025f,Press*.45f);const float Goal=-FMath::Max(Press,It.Set);It.DV+=((Goal-It.D)*120-It.DV*7)*Dt;It.D=FMath::Clamp(It.D+It.DV*Dt,-.65f,.25f);
		const FVector S=It.Home.GetScale3D()*FVector(1-It.D*.35f,1-It.D*.35f,1+It.D);T.SetScale3D(S);T.SetLocation(Base+(It.Home.GetLocation()-Base)*FVector(1,1,1+It.D));Rest=It.Set<.004f&&!Near&&FMath::Abs(It.D)<.004f&&FMath::Abs(It.DV)<.02f;break;
	}
	case EAct::Dangle:
		Spring(30,.9f,1.1f);Lean(FVector(Cn.X,Cn.Y,It.Box.Max.Z));Rest=It.A.Size()<.01f&&It.AV.Size()<.04f;break;
	case EAct::Fold:
	{
		It.D=FMath::FInterpTo(It.D,It.Set,Dt,9);Spring(60,4,.35f);It.V*=FMath::Exp(-4*Dt);It.W+=It.V*Dt;const AWet* Wt=AWet::Get(GetWorld());const float Soggy=Wt?FMath::Clamp(Wt->At(Cn)*3.f,0.f,1.f):0;It.Set=FMath::Min(.72f,It.Set+Soggy*Dt*.05f);
		T.SetScale3D(T.GetScale3D()*FVector(1+It.D*.18f,1+It.D*.1f,1-It.D));T.AddToTranslation(It.W);T.SetRotation(FQuat(FVector::ForwardVector,It.D*.25f)*T.GetRotation());Lean(Base+It.W);Rest=!Near&&It.V.Size()<2&&It.AV.Size()<.02f&&It.A.Size()<.004f&&FMath::Abs(It.D-It.Set)<.004f;break;
	}
	case EAct::Flutter:
	{
		T=It.Now;const FQuat Q=T.GetRotation();const FVector Nm=Q.GetUpVector();const float vn=FVector::DotProduct(It.V,Nm);It.V.Z-=420*Dt;It.V-=Nm*vn*(1-FMath::Exp(-6*Dt));It.V*=FMath::Exp(-.6f*Dt);It.W+=FVector::CrossProduct(Nm,It.V)*.00006f*vn;It.W*=FMath::Exp(-1.3f*Dt);
		if(Near){const FVector d=T.GetLocation()-J->Com();It.V+=(J->Vel()*.6f+d.GetSafeNormal()*200)*Dt*3;}
		FVector Nx=T.GetLocation()+It.V*Dt;FHitResult H;FCollisionQueryParams Qp;Qp.AddIgnoredActor(J.Get());Qp.AddIgnoredComponent(It.Comp.Get());const float Half=FMath::Min(E.Z,10.0);
		if(GetWorld()->LineTraceSingleByChannel(H,T.GetLocation()+FVector(0,0,8),Nx-FVector(0,0,Half),ECC_GameTraceChannel1,Qp)){Nx=H.ImpactPoint+H.ImpactNormal*Half;It.V*=FMath::Exp(-9*Dt);It.V.Z=FMath::Max(It.V.Z,0.0);It.W*=FMath::Exp(-7*Dt);
			// lie flat again
			const FVector Up=Nm.Z<0?-Nm:Nm;It.W+=FVector::CrossProduct(Up,H.ImpactNormal)*22*Dt;Rest=It.V.Size()<12&&It.W.Size()<.3f&&!Near;}
		const float a=It.W.Size()*Dt;FQuat Qn=Q;if(a>1e-5f)Qn=(FQuat(It.W.GetSafeNormal(),a)*Q).GetNormalized();T.SetRotation(Qn);T.SetLocation(Nx);
		if(It.bSolid){File(Soft,It.Box,Idx);It.bSolid=false;}It.Box=It.Box.ShiftBy(Nx-Cn);if(It.Comp.IsValid())It.Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);Write(It,T);
		if(Rest){It.bActive=false;const int32 x=FMath::FloorToInt(Nx.X/Cell),y=FMath::FloorToInt(Nx.Y/Cell);Grid.FindOrAdd(FIntPoint(x,y)).AddUnique(Idx);Soft.FindOrAdd(FIntPoint(x,y)).AddUnique(Idx);}
		else if(Nx.Z<-5000)It.bActive=false; // fell out of the world: stop following it down
		return;
	}
	default:Rest=true;break;
	}
	It.Still=Rest?It.Still+Dt:0;if(It.Still>.2f){It.bActive=false;if(It.Act!=EAct::Fold)T=It.Home;}
	Write(It,T);
}
void UTouch::Tick(float Dt)
{
	Super::Tick(Dt);if(!J.IsValid()){J=Cast<AJelly>(UGameplayStatics::GetPlayerPawn(this,0));if(!J.IsValid())return;}
	if(!bBuilt){BuildIn-=Dt;if(BuildIn<=0)Build();return;}
	if(!bBound){bBound=true;J->OnEvent.AddWeakLambda(this,[this](const FJellyEvent& Ev)
	{
		// a landing rings whatever was landed on, however big it is
		if(Ev.Kind!=FJellyEvent::Splat||Ev.Power<150)return;FHitResult H;FCollisionQueryParams Q;Q.AddIgnoredActor(J.Get());if(!GetWorld()->LineTraceSingleByChannel(H,J->Com(),Ev.P-Ev.N*40,ECC_GameTraceChannel1,Q))return;
		if(auto* L=ByComp.Find(H.GetComponent())){const int32 i=Cast<UInstancedStaticMeshComponent>(H.GetComponent())?H.Item:0;if(L->IsValidIndex(i)){FItem& It=Items[(*L)[i]];It.Ready=Clock;Sound=FMath::Max(Sound,1.f);Meet(It,H.ImpactPoint,Ev.Power);}}
	});}
	const double t0=FPlatformTime::Seconds();Dt=FMath::Min(Dt,1/30.f);if(Dt<=0)return;Frame++;Sound=FMath::Min(4.f,Sound+Dt*9);
	const FVector C=J->Com(),V=J->Vel();const float R=50*J->Size,Sp=V.Size();
	// solid things by the physics scene, soft scenery by its box
	auto See=[&](int32 K,const FVector& At)
	{
		FItem& It=Items[K];const bool New=It.Stamp+1<Frame&&It.Stamp!=Frame;const bool Again=Sp>240&&Clock>=It.Ready+.5f;It.Stamp=Frame;
		if(New||Again){const FVector d=(At-C).GetSafeNormal();const float Into=FMath::Max((float)FVector::DotProduct(V,d),Sp*.45f);Meet(It,At,Into);}
	};
	Clock+=Dt;
	TArray<FOverlapResult> Ov;FCollisionQueryParams Q(SCENE_QUERY_STAT(Touch),false,J.Get());GetWorld()->OverlapMultiByChannel(Ov,C,FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R+5),Q);
	for(const FOverlapResult& O:Ov)if(auto* L=ByComp.Find(O.GetComponent())){const int32 i=Cast<UInstancedStaticMeshComponent>(O.GetComponent())?O.ItemIndex:0;if(L->IsValidIndex(i)){const int32 K=(*L)[i];See(K,Items[K].Box.GetClosestPointTo(C));}}
	const FBox Me=FBox::BuildAABB(C,FVector(R));
	for(int32 x=FMath::FloorToInt(Me.Min.X/Cell);x<=FMath::FloorToInt(Me.Max.X/Cell);x++)for(int32 y=FMath::FloorToInt(Me.Min.Y/Cell);y<=FMath::FloorToInt(Me.Max.Y/Cell);y++)if(auto* L=Soft.Find(FIntPoint(x,y)))for(int32 K:*L)
	{
		FItem& It=Items[K];if(It.bSolid||It.bHidden||It.Stamp==Frame)continue;const FVector Ex=It.Box.GetExtent();const FBox B=FBox::BuildAABB(It.Box.GetCenter(),FVector(Ex.X*.7,Ex.Y*.7,Ex.Z*.9));
		if(B.ComputeSquaredDistanceToPoint(C)<R*R)See(K,B.GetClosestPointTo(C));
	}
	// clench beside something and it feels the thump through the ground
	if(J->In.Clench&&!bClench)
	{
		const FBox Th=FBox::BuildAABB(C,FVector(R*3));TArray<int32> Hit;for(int32 x=FMath::FloorToInt(Th.Min.X/Cell);x<=FMath::FloorToInt(Th.Max.X/Cell);x++)for(int32 y=FMath::FloorToInt(Th.Min.Y/Cell);y<=FMath::FloorToInt(Th.Max.Y/Cell);y++)if(auto* L=Grid.Find(FIntPoint(x,y)))for(int32 K:*L)
		{const FItem& It=Items[K];if(!It.bHidden&&It.Act!=EAct::Voice&&It.Box.GetExtent().Size()<600&&It.Box.ComputeSquaredDistanceToPoint(C)<R*R*5)Hit.AddUnique(K);}
		int32 n=0;for(int32 K:Hit){if(n++>10)break;Items[K].Ready=Clock;Meet(Items[K],Items[K].Box.GetClosestPointTo(C),150);}
	}
	bClench=J->In.Clench;
	for(int32 i=Active.Num()-1;i>=0;i--){Act(Active[i],Dt);if(!Items[Active[i]].bActive)Active.RemoveAtSwap(i);}
	// the burning spots
	Sizzle=FMath::Max(0.f,Sizzle-Dt);
	for(int32 i=0;i<Spots.Num();i++)
	{
		if(auto* L=SpotLights[i].Get())if(FVector::DistSquared(C,Spots[i])<1e7f)L->SetIntensity(5000*(1+.08f*FMath::Sin(Frame*.31f+i)));
		if(Sizzle<=0&&FVector::Dist2D(C,Spots[i])<R*.7f&&FMath::Abs(C.Z-Spots[i].Z)<R*1.6f){Sizzle=1.2f;UGSound(this,"salt_fizz",Spots[i],1,1.2f);if(AGoo* G=AGoo::Get(GetWorld()))G->Dust(Spots[i]+FVector(0,0,6),FVector::UpVector,240,12,16,FLinearColor(.7f,.7f,.7f));J->Kick(FVector((C-Spots[i]).GetSafeNormal2D()*220)+FVector(0,0,380));}
	}
	// the ball of twine pays out behind itself
	if(auto* B=Ball.Get())if(Twine.IsValid()&&B->IsSimulatingPhysics())
	{
		const FVector At=B->Bounds.Origin-FVector(0,0,B->Bounds.BoxExtent.Z*.82f);const float d=FVector::Dist(At,BallAt);
		if(d>30&&d<300&&Strands<400){Strands++;Twine->AddInstance(FTransform(FRotationMatrix::MakeFromZ((At-BallAt)/d).ToQuat(),(At+BallAt)*.5f,FVector(.035f,.035f,d/100*1.08f)),true);}if(d>30)BallAt=At;
	}
	// crumbs
	bool Dirty=false;for(FBit& b:Bits)
	{
		if(!b.Live){if(FVector::DistSquared(b.P,C)<R*R&&Sp>120){b.Live=true;b.Age=0;b.V=V*.4f+FVector(0,0,90);}else continue;}
		b.Age+=Dt;b.V.Z-=980*Dt;FVector Nx=b.P+b.V*Dt;FHitResult H;if(GetWorld()->LineTraceSingleByChannel(H,b.P+FVector(0,0,3),Nx-FVector(0,0,2),ECC_GameTraceChannel1,Q)){Nx=H.ImpactPoint+H.ImpactNormal*2;b.V=b.V.MirrorByVector(H.ImpactNormal)*.2f;if(b.V.Size()<40)b.Live=false;}if(b.Age>4)b.Live=false;b.P=Nx;Crumbs->UpdateInstanceTransform(b.Ism,FTransform(b.Q,b.P,FVector(b.S)),true,false,true);Dirty=true;
	}
	if(Dirty)Crumbs->MarkRenderStateDirty();
	Ms=(FPlatformTime::Seconds()-t0)*1000;Watch();
}
// ---- measuring, for Docs/TOUCH_TABLE.md
int32 UTouch::Pick(const FString& Nm) const
{
	int32 Best=-1;float D=1e18f;for(int32 i=0;i<Items.Num();i++){const FItem& It=Items[i];if(It.Name!=Nm||It.bHidden)continue;const float d=PathDist(It.Box.GetCenter());if(d<D){D=d;Best=i;}}return Best;
}
void UTouch::List() const
{
	TMap<FString,int32> N;for(const FItem& It:Items)N.FindOrAdd(It.Name)++;
	for(const auto& k:N){const int32 i=Pick(k.Key);if(i<0)continue;const FItem& It=Items[i];const UMaterialInterface* M=It.Comp.IsValid()?It.Comp->GetMaterial(0):nullptr;
		UE_LOG(LogUG,Display,TEXT("TL|%s|%d|%s|%s|%.0f|%d|%s|%s|%.0f"),*k.Key,k.Value,*It.Class,*It.Stuff,PathDist(It.Box.GetCenter()),It.bSolid,*GetNameSafe(M),*It.Box.GetCenter().ToCompactString(),It.Box.GetExtent().Size());}
}
bool UTouch::Go(const FString& Nm,float Run)
{
	Probe=FProbe();const int32 K=Pick(Nm);if(K<0||!J.IsValid())return false;FItem& It=Items[K];const FVector C=It.Box.GetCenter(),E=It.Box.GetExtent();const float R=50*J->Size;
	// a place to stand: some side of it with a floor, a clear view and room
	FCollisionQueryParams Q;Q.AddIgnoredActor(J.Get());FCollisionQueryParams Q2=Q;if(It.Comp.IsValid())Q2.AddIgnoredComponent(It.Comp.Get());
	FVector Best=C+FVector(-(E.Size2D()+R+Run),0,E.Z+R);float Score=-1e9;
	for(int32 a=0;a<16;a++)
	{
		const FVector d=FRotator(0,a*22.5f,0).Vector();const float Edge=FMath::Min(E.X/FMath::Max(.01f,(float)FMath::Abs(d.X)),E.Y/FMath::Max(.01f,(float)FMath::Abs(d.Y)));
		const FVector At=C+d*(FMath::Min(Edge,400.f)+R+Run);FHitResult H;if(!GetWorld()->LineTraceSingleByChannel(H,FVector(At.X,At.Y,It.Box.Max.Z+R+60),FVector(At.X,At.Y,It.Box.Min.Z-500),ECC_GameTraceChannel1,Q))continue;
		const FVector P=H.ImpactPoint+FVector(0,0,R+4);float s=-FMath::Abs(P.Z-R-It.Box.Min.Z);
		if(GetWorld()->OverlapBlockingTestByChannel(P+FVector(0,0,3),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R*.9f),Q))s-=600;
		if(GetWorld()->SweepSingleByChannel(H,P+FVector(0,0,8),FVector(C.X,C.Y,P.Z+8),FQuat::Identity,ECC_GameTraceChannel1,FCollisionShape::MakeSphere(R*.5f),Q2))s-=300;
		if(s>Score){Score=s;Best=P;}
	}
	J->Place(Best);{float* q=J->Body.Q;for(int32 i=0;i<9;i++)q[i]=i%4?0.f:1.f;J->Body.Omega=Gel::V3();J->Body.Vel=Gel::V3();}const float Yaw=(C-Best).Rotation().Yaw;J->View=FVector2D(Yaw,-18);J->Essence=EEssence::None;
	Probe.K=K;Probe.Says=It.Says;Probe.Wet=AWet::Get(GetWorld())?AWet::Get(GetWorld())->At(FVector(C.X,C.Y,It.Box.Max.Z-4)):0;
	if(auto* Cm=It.Comp.Get()){AActor* A=Cm->GetOwner();TArray<UStaticMeshComponent*> Cs;if(Cast<UInstancedStaticMeshComponent>(Cm))Cs.Add(Cm);else A->GetComponents(Cs);for(auto* c:Cs){Probe.Was.Add({c,c==Cm?Read(It):c->GetComponentTransform()});}Probe.Data=Cm->GetCustomPrimitiveData().Data;}
	return true;
}
void UTouch::Watch()
{
	if(Probe.K<0)return;FItem& It=Items[Probe.K];Probe.Reached|=It.Stamp>=Frame-1&&It.Stamp>0;
	for(const auto& W:Probe.Was)
	{
		auto* C=W.Key.Get();if(!C)continue;const FTransform T=C==It.Comp.Get()?Read(It):C->GetComponentTransform();
		Probe.Moved=FMath::Max(Probe.Moved,(float)FVector::Dist(T.GetLocation(),W.Value.GetLocation()));Probe.Turned=FMath::Max(Probe.Turned,(float)FMath::RadiansToDegrees(T.GetRotation().AngularDistance(W.Value.GetRotation())));
		Probe.Scaled=FMath::Max(Probe.Scaled,(float)(T.GetScale3D()-W.Value.GetScale3D()).GetAbsMax()/FMath::Max(.01f,(float)W.Value.GetScale3D().GetAbsMax()));if(!C->IsVisible())Probe.Hidden=true;
	}
	if(auto* C=It.Comp.Get()){const auto& D=C->GetCustomPrimitiveData().Data;for(int32 i=0;i<D.Num();i++)if(i!=4&&FMath::Abs(D[i]-(Probe.Data.IsValidIndex(i)?Probe.Data[i]:0))>.5f)Probe.Scaled=FMath::Max(Probe.Scaled,.05f);}
	Probe.Hidden|=It.bHidden;
}
void UTouch::End(const FString& Try)
{
	if(Probe.K<0)return;const FItem& It=Items[Probe.K];const float Wet=(AWet::Get(GetWorld())?AWet::Get(GetWorld())->At(FVector(It.Box.GetCenter().X,It.Box.GetCenter().Y,It.Box.Max.Z-4)):0)-Probe.Wet;
	UE_LOG(LogUG,Display,TEXT("TR|%s|%s|%d|%.1f|%.1f|%.3f|%d|%d|%.3f"),*It.Name,*Try,Probe.Reached,Probe.Moved,Probe.Turned,Probe.Scaled,It.Says-Probe.Says,Probe.Hidden,Wet);Probe.K=-1;
}
namespace Tch
{
	UTouch* Of(const UWorld* W){return W->GetSubsystem<UTouch>();}
	FBotWord T1(TEXT("touchlist"),[](UWorld* W,const TArray<FString>&){Of(W)->List();});
	FBotWord T2(TEXT("touchgo"),[](UWorld* W,const TArray<FString>& A){if(A.Num())Of(W)->Go(A[0],A.Num()>1?FCString::Atof(*A[1]):90);});
	FBotWord T3(TEXT("touchend"),[](UWorld* W,const TArray<FString>& A){if(A.Num())Of(W)->End(A[0]);});
	FBotWord T4(TEXT("touchoff"),[](UWorld* W,const TArray<FString>&){Of(W)->bOff=true;});
	FBotRead T5(TEXT("touchms"),[](const UWorld* W){return (double)Of(W)->Ms;});
}
