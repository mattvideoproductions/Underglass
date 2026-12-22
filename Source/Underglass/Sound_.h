#pragma once
#include "CoreMinimal.h"
/** A sound of a named family at a place; Vol is the strength of the event, so a soft one is darker as well as quieter. Synthesised live (Voice/). */
void UGSound(const UObject* Ctx,const FString& Family,const FVector& P,float Vol=1,float Pitch=1);
void UGPreloadSounds();
/** A real contact: Stuff is a material name (clay, wood, glass, brass, tin, ceramic, stone, paper, leaf, soil, moss, chitin, cork, fungus),
 *  Speed the closing speed in uu/s, Mass of the lighter body in kg, SizeUU the radius of the thing that rings. Soft = hit by gel. */
void UGContact(const UObject* Ctx,FName Stuff,const FVector& P,float Speed,float Mass,float SizeUU,bool bSoft=false);
/** Keeps a continuous sound alive (rolling, water, wings, legs): call every tick while it is true. Key tells two sources apart. */
void UGVoiceLoop(const UObject* Ctx,const FString& Family,uint32 Key,const FVector& P,float Level,float Rate=1,float SizeUU=100,FName Stuff=NAME_None);
