#pragma once
// Live contact synthesiser. No Unreal headers: the game (Voice_.cpp) and Tools/voice_render compile the same code.
#include <atomic>
#include <cstddef>
#include <cstdint>
namespace Vox
{
constexpr float MixGain=1.4f;   // the whole mix sits near -20 LUFS; the game and the offline render share it
constexpr int Rate=48000, Block=256, Chunk=32, MaxVoices=32, MaxModes=40, MaxPings=96, MaxNoise=4, MaxNoiseWide=20, MaxTones=96, MaxGrains=2;
enum Mat:int { Wood,Clay,Ceramic,Glass,Brass,Tin,Stone,Paper,Leaf,Soil,Moss,Chitin,Cork,Fungus,Gel,Ice,NumMat };
const char* MatName(int M); int MatFromName(const char* N);
enum CmdType:int { CmdHit,CmdLoop,CmdGel,CmdListener,CmdDuck };
/** One message from the game. The same struct, printed as a line of text, is the event log.
 *  Hit/Loop: P = x y z | strength | size(uu radius) | wet | damped | occluded | pitch | rate | hard(0 soft gel..1 hard..2 frost)
 *  Gel:      P = x y z | size | speed | touching(0..1) | released(0..1) | gained(0..1) | wet | stretch | omega | accel | melt | frost | surfaceSize
 *  Listener: P = x y z | rightx righty rightz | spaceBench | spaceTube        Duck: P0 = 0..1 */
struct Cmd { int Type=CmdHit; int Fam=-1; int Mat=0; uint32_t Key=0; float P[15]={0}; };
int FamilyId(const char* Name); const char* FamilyName(int Id); int NumFamilies(); bool FamilyLoops(int Id);
/** The event log is these two, one line per message: time type family material key p0..p14 */
int FormatCmd(const Cmd& C,double T,char* Out,size_t N); bool ParseCmd(const char* Line,double& T,Cmd& C);
struct Stats { int Voices=0, Peak=0; unsigned Dropped=0, Stolen=0; };
class Engine
{
public:
	Engine(); ~Engine();
	bool Push(const Cmd& C);                          // any one game thread; lock free
	void Render(float* Out,int Frames);               // interleaved stereo, audio thread; never allocates
	bool LoadBank(const void* Data,size_t Bytes);     // recorded grains (Pixabay effects, see ASSET_ORIGINS); call before rendering
	float Duck() const;                               // 0..1, how far the world should step back
	Stats GetStats() const;
	/** For the check only: the output sample at which each strike, burst or snap of the model begins. */
	void TapOnsets(unsigned* Out,int Max,int* Count);
	void SetGain(float G); void SetReverb(float Amount);
	struct Impl;
private:
	Impl* I;
};
}
