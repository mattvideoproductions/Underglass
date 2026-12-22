#include "GooFluid.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>
namespace Gel
{
static inline float C01(float v){return v<0?0:v>1?1:v;}
int GooFluid::Add(const V3&X,const V3&V,float R,float Life)
{
	if((int)D.size()>=Max){int k=-1;float a=-1;for(int i=0;i<(int)D.size();i++)if(!D[i].Held&&D[i].Age/D[i].Life>a){a=D[i].Age/D[i].Life;k=i;}if(k<0)return -1;for(size_t b=0;b<Bonds.size();)if(Bonds[b].A==k||Bonds[b].B==k){Bonds[b]=Bonds.back();Bonds.pop_back();}else b++;D[k]=GooDot();D[k].X=D[k].Xp=X;D[k].V=V;D[k].R=R;D[k].Life=Life;return k;}
	GooDot d;d.X=d.Xp=X;d.V=V;d.R=R;d.Life=Life;D.push_back(d);return (int)D.size()-1;
}
void GooFluid::Wake(const V3&P,float R){for(auto&d:D)if(d.Asleep){V3 q=d.X-P;if(Dot(q,q)<R*R){d.Asleep=false;d.Still=0;}}}
int GooFluid::Awake() const{int n=0;for(auto&d:D)n+=!d.Asleep;return n;}
void GooFluid::Neighbours()
{
	const int n=(int)D.size();if(Head.size()!=8192)Head.resize(8192);std::fill(Head.begin(),Head.end(),-1);Next.resize(n);const float ih=1/H;
	for(int i=0;i<n;i++){int k=Key((int)std::floor(D[i].X.x*ih),(int)std::floor(D[i].X.y*ih),(int)std::floor(D[i].X.z*ih));Next[i]=Head[k];Head[k]=i;}
	const int M=48;Start.resize(n);List.resize(size_t(n)*M);
	Parallel(n,[&](int i){int c=0;if(!D[i].Asleep){const V3 p=D[i].X;const int x=(int)std::floor(p.x*ih),y=(int)std::floor(p.y*ih),z=(int)std::floor(p.z*ih);int Seen[27],ns=0;
		for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int e=-1;e<=1;e++){const int k=Key(x+a,y+b,z+e);bool dup=false;for(int s=0;s<ns;s++)if(Seen[s]==k)dup=true;if(dup)continue;Seen[ns++]=k;for(int j=Head[k];j>=0&&c<M;j=Next[j])if(j!=i){V3 q=D[j].X-p;if(Dot(q,q)<H*H)List[size_t(i)*M+c++]=j;}}}Start[i]=c;});
}
void GooFluid::Threads(float Dt)
{
	const int n=(int)D.size();NB.assign(n,0);for(auto&b:Bonds){NB[b.A]++;NB[b.B]++;}
	for(size_t q=0;q<Bonds.size();)
	{
		auto&b=Bonds[q];auto&a=D[b.A];auto&c=D[b.B];b.Age+=Dt;V3 e=c.X-a.X;const float l=Len(e);b.Len=l;
		if(l>b.Max||b.Age>2.2f||(l<Gap*1.05f&&b.Age>.12f)){const bool snap=l>Gap*2.6f;const V3 m=(a.X+c.X)*.5f,v=(a.V+c.V)*.5f;const float w=b.W;Bonds[q]=Bonds.back();Bonds.pop_back();if(snap&&(int)D.size()<Max)Add(m,v,std::max(1.1f,w*.55f),6);continue;}
		e=e*(1/std::max(l,1e-3f));b.Rest+=(l-b.Rest)*std::min(1.f,Dt*7);const float pull=std::min(2600.f,(l-b.Rest)*420.f+(l>Gap?240.f:0.f))*Dt,vr=Dot(c.V-a.V,e)*std::min(.35f,Dt*16);const V3 j=e*(pull+vr);
		const float wa=a.Held?0.f:c.Held?1.f:.5f,wc=c.Held?0.f:a.Held?1.f:.5f;if(!a.Asleep)a.V+=j*wa;if(!c.Asleep)c.V-=j*wc;q++;
	}
	const int M=48;for(int i=0;i<n&&(int)Bonds.size()<MaxBonds;i++){auto&d=D[i];if(d.Asleep||NB[i]>=2||(d.Rho>Rho0*.95f&&!d.Held))continue;const int*L=&List[size_t(i)*M];for(int k=0;k<Start[i];k++){const int j=L[k];if(NB[j]>=2||(d.Held&&D[j].Held))continue;const V3 e=D[j].X-d.X;const float l=Len(e);if(l<Gap*1.25f||Dot(D[j].V-d.V,e)<18*l)continue;bool dup=false;for(auto&b:Bonds)if((b.A==i&&b.B==j)||(b.A==j&&b.B==i)){dup=true;break;}if(dup)continue;GooBond b;b.A=i;b.B=j;b.Rest=b.Len=l;const unsigned h=unsigned(i)*2654435761u^unsigned(j)*40503u^unsigned(Tick);b.Max=Gap*(4.f+float((h>>8)%100)*.09f);b.W=(d.R+D[j].R)*.5f;Bonds.push_back(b);NB[i]++;NB[j]++;break;}}
}
void GooFluid::Step(float Dt)
{
	int n=(int)D.size();if(!n)return;Tick++;const int M=48;const float idt=1/Dt,ih=1/H,g=Gravity;Dx.assign(n,V3());Dv.assign(n,V3());
	Neighbours();Threads(Dt);if((int)D.size()!=n){Dx.resize(D.size());Dv.resize(D.size());Start.resize(D.size(),0);List.resize(D.size()*48);for(size_t q=n;q<D.size();q++)Start[q]=0;n=(int)D.size();}
	// thick: neighbours share their motion. Two rounds, so a strand drags along instead of raining
	for(int r=0;r<2;r++){Parallel(n,[&](int i){auto&d=D[i];Dv[i]=V3();if(d.Asleep||d.Held)return;V3 s;float w=0;const int*L=&List[size_t(i)*M];for(int k=0;k<Start[i];k++){const auto&o=D[L[k]];const float q=1-Len(o.X-d.X)*ih;if(q<=0)continue;const float a=q*(o.Held?3.f:1.f);s+=(o.V-d.V)*a;w+=a;}if(w>0)Dv[i]=s*(Thick*std::min(1.f,w*.8f)/w);});for(int i=0;i<n;i++)D[i].V+=Dv[i];}
	Parallel(n,[&](int i){auto&d=D[i];d.Age+=Dt;if(d.Held||d.Asleep){d.Xp=d.X;return;}
		d.V.z-=g*Dt;const float s=Len(d.V);if(s>2600)d.V=d.V*(2600/s);
		if(d.On){const V3 rel=d.V-d.CV;const float vn=Dot(rel,d.N);V3 t=rel-d.N*vn;t=t*std::exp(-Grip*(1-.72f*d.Slick)*Dt);d.V=d.CV+t+d.N*(vn-Cling*Dt);}
		d.Xp=d.X;d.X+=d.V*Dt;
		// surfaces: a fast dot sweeps its path, a lying dot looks down at what it lies on now and then
		const V3 mv=d.X-d.Xp;const float l=Len(mv);
		if(d.On){if(((Tick+i)&3)==0||l>Gap*.4f){GooHit h=Cast(d.X+d.N*(d.R*1.6f+l),d.X-d.N*(d.R*2.2f),true);if(h.Hit){d.CP=h.P;d.N=h.N;d.CV=h.Vel;d.Body=h.Body;d.Slick=h.Slick;}else{d.On=false;}}}
		else if(l>1e-4f){const V3 u=mv*(1/l);GooHit h=Cast(d.Xp,d.X+u*(d.R*.9f),false);if(h.Hit){d.On=true;d.CP=h.P;d.N=h.N;d.CV=h.Vel;d.Body=h.Body;d.Slick=h.Slick;d.Still=0;}}
	});
	for(int it=0;it<3;it++)
	{
		Parallel(n,[&](int i){auto&d=D[i];float a=0,b=0;if(d.Asleep){d.Rho=Rho0;d.Near=0;return;}const int*L=&List[size_t(i)*M];for(int k=0;k<Start[i];k++){const float q=1-Len(D[L[k]].X-d.X)*ih;if(q>0){a+=q*q;b+=q*q*q;}}d.Rho=a;d.Near=b;});
		const float dd=Dt*Dt*.5f;
		Parallel(n,[&](int i){auto&d=D[i];Dx[i]=V3();if(d.Asleep||d.Held)return;const float P=std::max(K*(d.Rho-Rho0),-K*1.5f),Q=KNear*d.Near;const int*L=&List[size_t(i)*M];V3 s;
			for(int k=0;k<Start[i];k++){const auto&o=D[L[k]];V3 e=o.X-d.X;const float l=Len(e);const float q=1-l*ih;if(q<=0)continue;e=l>1e-3f?e*(1/l):V3(0.3f*((i%3)-1),0.3f*((i%5)-2),.2f);const float Po=std::max(K*(o.Rho-Rho0),-K*1.5f),Qo=KNear*o.Near;s-=e*(((P+Po)*q+(Q+Qo)*q*q)*dd);}
			const float l=Len(s),m=Gap*.22f;if(l>m)s=s*(m/l);Dx[i]=s;});
		Parallel(n,[&](int i){auto&d=D[i];if(d.Asleep||d.Held)return;V3 mv=Dx[i]*.55f;if(d.On){const V3 nn=d.N*Dot(mv,d.N);V3 t=mv-nn;mv=nn+t*(d.Rho<Rho0?.10f:.6f);}d.X+=mv;if(d.On){const float h=Dot(d.X-d.CP,d.N)-d.R*.55f;if(h<0)d.X-=d.N*h;else if(h>d.R*2.6f)d.On=false;}});
	}
	Parallel(n,[&](int i){auto&d=D[i];if(d.Held||d.Asleep)return;d.V=(d.X-d.Xp)*idt;const V3 rel=d.On?d.V-d.CV:d.V;const float s=Len(rel);if(s<11&&(d.On||Start[i]>4))d.Still+=Dt;else d.Still=std::max(0.f,d.Still-Dt*2);if(d.Still>.7f&&(d.On?d.N.z>.35f:d.Age>1.f)&&Len(d.CV)<2){d.Asleep=true;d.V=V3();}});
	for(int i=n-1;i>=0;i--){auto&d=D[i];d.Dry=C01((d.Age-d.Life)/2.5f);if((d.Dry>=1&&!d.Held)||d.X.z<-4200||!std::isfinite(d.X.x+d.X.y+d.X.z)){const int last=(int)D.size()-1;for(size_t b=0;b<Bonds.size();){auto&q=Bonds[b];if(q.A==i||q.B==i){Bonds[b]=Bonds.back();Bonds.pop_back();continue;}if(q.A==last)q.A=i;if(q.B==last)q.B=i;b++;}D[i]=D.back();D.pop_back();}}
}
// ---- skin
bool GooSkin::Build(const GooFluid&F)
{
	const int S=8;const float BW=Cell*S;auto Fl=[](float v){return (int)std::floor(v);};std::unordered_map<uint64_t,int> Map;std::vector<Block> Old;Old.swap(B);std::unordered_map<uint64_t,int> OM;auto KeyOf=[](int x,int y,int z){return (uint64_t(x+100000)<<42)|(uint64_t(y+100000)<<21)|uint64_t(z+100000);};for(int i=0;i<(int)Old.size();i++)OM[KeyOf(Old[i].x,Old[i].y,Old[i].z)]=i;
	for(int i=0;i<(int)F.D.size();i++){const auto&d=F.D[i];if(d.Hide)continue;const float r=d.R*3.6f+Cell;const int a[3]={Fl((d.X.x-r)/BW),Fl((d.X.y-r)/BW),Fl((d.X.z-r)/BW)},b[3]={Fl((d.X.x+r)/BW),Fl((d.X.y+r)/BW),Fl((d.X.z+r)/BW)};
		for(int x=a[0];x<=b[0];x++)for(int y=a[1];y<=b[1];y++)for(int z=a[2];z<=b[2];z++){const uint64_t k=KeyOf(x,y,z);auto it=Map.find(k);int q;if(it==Map.end()){q=(int)B.size();Map[k]=q;Block bl;bl.x=x;bl.y=y;bl.z=z;B.push_back(bl);}else q=it->second;Block&t=B[q];t.Dots.push_back(i);const uint64_t h=uint64_t(int64_t(d.X.x*8)*7919+int64_t(d.X.y*8)*104729+int64_t(d.X.z*8)*1299709+int64_t(d.R*(1-d.Dry)*64)*15485863+int64_t(C01(d.Age/d.Life)*24));t.Sig+=h*(h|1);}}
	std::vector<int> Work;bool Changed=B.size()!=Old.size();for(int i=0;i<(int)B.size();i++){Block&b=B[i];auto it=OM.find(KeyOf(b.x,b.y,b.z));if(it!=OM.end()&&Old[it->second].Sig==b.Sig){Block&o=Old[it->second];b.P.swap(o.P);b.N.swap(o.N);b.T.swap(o.T);b.A.swap(o.A);b.I.swap(o.I);}else{Work.push_back(i);Changed=true;}}
	Blocks=(int)B.size();Built=(int)Work.size();if(!Changed)return false;
	Parallel((int)Work.size(),[&](int w){Fill(B[Work[w]],F);});
	P.clear();N.clear();T.clear();A.clear();I.clear();for(auto&b:B){const int o=(int)P.size();P.insert(P.end(),b.P.begin(),b.P.end());N.insert(N.end(),b.N.begin(),b.N.end());T.insert(T.end(),b.T.begin(),b.T.end());A.insert(A.end(),b.A.begin(),b.A.end());for(int i:b.I)I.push_back(i+o);}
	return true;
}
void GooSkin::Fill(Block&b,const GooFluid&F)
{
	const int S=8,W=S+2;const V3 O((b.x*S-1)*Cell,(b.y*S-1)*Cell,(b.z*S-1)*Cell);float f[W*W*W]={0},th[W*W*W]={0},ag[W*W*W]={0};V3 gr[W*W*W];auto Ix=[&](int x,int y,int z){return (z*W+y)*W+x;};
	for(int id:b.Dots)
	{
		const auto&d=F.D[id];const float sh=1-d.Dry;const float R=d.R*2.55f*std::sqrt(std::max(0.f,sh));if(R<.4f)continue;
		// a lying dot is a flat pad, a flying one is drawn out along its way: that is what makes films and threads instead of beads
		V3 ax(0,0,1);float a=1,c=1;if(d.On){ax=d.N;const float s=C01(d.Still*2+.35f);a=1-.42f*s;c=1+.32f*s;}else{const float sp=Len(d.V);if(sp>40){ax=d.V*(1/sp);const float s=C01(sp/900);a=1+.75f*s;c=1-.24f*s;}}
		const float ia=1/(a*R),ic=1/(c*R),Rm=R*std::max(a,c);const float px=(d.X.x-O.x)/Cell,py=(d.X.y-O.y)/Cell,pz=(d.X.z-O.z)/Cell,rc=Rm/Cell;const float age=C01(d.Age/d.Life);
		for(int z=std::max(0,(int)std::ceil(pz-rc));z<=std::min(W-1,(int)std::floor(pz+rc));z++)for(int y=std::max(0,(int)std::ceil(py-rc));y<=std::min(W-1,(int)std::floor(py+rc));y++)for(int x=std::max(0,(int)std::ceil(px-rc));x<=std::min(W-1,(int)std::floor(px+rc));x++)
		{
			const V3 q((x-px)*Cell,(y-py)*Cell,(z-pz)*Cell);const float h=Dot(q,ax);const V3 t=q-ax*h;const float e=h*h*ia*ia+Dot(t,t)*ic*ic;if(e>=1)continue;const float w=(1-e)*(1-e);const int k=Ix(x,y,z);const float v=w*(1-e);f[k]+=v;const V3 ge=ax*(h*ia*ia)+t*(ic*ic);gr[k]+=ge*(6*w);th[k]+=v*d.R;ag[k]+=v*age;
		}
	}
	b.P.clear();b.N.clear();b.T.clear();b.A.clear();b.I.clear();int id[W*W*W];std::fill(id,id+W*W*W,-1);static const int E[12][2]={{0,1},{2,3},{4,5},{6,7},{0,2},{1,3},{4,6},{5,7},{0,4},{1,5},{2,6},{3,7}};
	for(int z=0;z<W-1;z++)for(int y=0;y<W-1;y++)for(int x=0;x<W-1;x++)
	{
		int c[8];int m=0;for(int k=0;k<8;k++){c[k]=Ix(x+(k&1),y+((k>>1)&1),z+((k>>2)&1));if(f[c[k]]>Level)m|=1<<k;}if(m==0||m==255)continue;V3 p,g;float n=0,t=0,a=0,fw=0;
		for(auto&e:E){const int i=e[0],j=e[1];if(((m>>i)&1)==((m>>j)&1))continue;const float u=(Level-f[c[i]])/(f[c[j]]-f[c[i]]);const V3 Av(float(i&1),float((i>>1)&1),float((i>>2)&1)),Bv(float(j&1),float((j>>1)&1),float((j>>2)&1));p+=Av+(Bv-Av)*u;g+=gr[c[i]]*(1-u)+gr[c[j]]*u;n++;}
		for(int k=0;k<8;k++){t+=th[c[k]];a+=ag[c[k]];fw+=f[c[k]];}
		p=p*(1/n);id[Ix(x,y,z)]=(int)b.P.size();b.P.push_back(O+V3(x+p.x,y+p.y,z+p.z)*Cell);const float gl=Len(g);b.N.push_back(gl>1e-6f?g*(1/gl):V3(0,0,1));b.T.push_back(t/std::max(fw,1e-4f)*std::min(4.f,.6f+fw*.22f));b.A.push_back(a/std::max(fw,1e-4f));
	}
	auto Quad=[&](int a,int b1,int c,int d,bool flip){if(a<0||b1<0||c<0||d<0)return;if(flip){int t[6]={a,c,b1,a,d,c};b.I.insert(b.I.end(),t,t+6);}else{int t[6]={a,b1,c,a,c,d};b.I.insert(b.I.end(),t,t+6);}};
	for(int z=1;z<=S;z++)for(int y=1;y<=S;y++)for(int x=1;x<=S;x++)
	{
		const bool s=f[Ix(x,y,z)]>Level;
		if((f[Ix(x+1,y,z)]>Level)!=s)Quad(id[Ix(x,y-1,z-1)],id[Ix(x,y,z-1)],id[Ix(x,y,z)],id[Ix(x,y-1,z)],!s);
		if((f[Ix(x,y+1,z)]>Level)!=s)Quad(id[Ix(x-1,y,z-1)],id[Ix(x-1,y,z)],id[Ix(x,y,z)],id[Ix(x,y,z-1)],!s);
		if((f[Ix(x,y,z+1)]>Level)!=s)Quad(id[Ix(x-1,y-1,z)],id[Ix(x,y-1,z)],id[Ix(x,y,z)],id[Ix(x-1,y,z)],!s);
	}
}
}
