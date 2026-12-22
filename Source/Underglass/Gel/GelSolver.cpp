#include "GelSolver.h"
#include <cmath>
#include <cstring>
#include <algorithm>
namespace Gel
{
float Len(const V3&a){return std::sqrt(Dot(a,a));}
V3 Norm(const V3&a){float l=Len(a);return l>1e-8f?a*(1/l):V3(0,0,1);}
static const float PA=0.01f; // Pa in kg/(cm s^2)

bool Solver::Load(const unsigned char*D_,size_t Bytes)
{
	if(Bytes<36)return false; const int*h=(const int*)D_; if(h[0]!=0x4C4547)return false;
	NV=h[1];NS=h[2];NT=h[3];NC=h[4];NK=h[5];NKT=h[6];int nnz=h[7];NF=h[8];
	const unsigned char*p=D_+36; size_t need=36+NV*12ull+NT*16ull+(NC+1)*4ull+NF*12ull+NKT*12ull+(NK+1)*4ull+nnz*8ull; if(Bytes<need)return false;
	auto rd=[&](void*o,size_t n){std::memcpy(o,p,n);p+=n;};
	Rest.resize(NV);rd(Rest.data(),NV*12ull);Tet.resize(NT*4);rd(Tet.data(),NT*16ull);ColorStart.resize(NC+1);rd(ColorStart.data(),(NC+1)*4ull);
	Face.resize(NF*3);rd(Face.data(),NF*12ull);SkinTri.resize(NKT*3);rd(SkinTri.data(),NKT*12ull);
	SkRow.resize(NK+1);rd(SkRow.data(),(NK+1)*4ull);SkCol.resize(nnz);rd(SkCol.data(),nnz*4ull);SkW.resize(nnz);rd(SkW.data(),nnz*4ull);
	X.resize(NV);Xp.resize(NV);V.assign(NV,V3());W.resize(NV);M.resize(NV);TR.resize(NT);Contacts.assign(NS,Contact());Anchors.assign(NS,Anchor());Reaction.assign(NS,V3());
	{	// neighbours: along the surface for surface vertices, through the tets for the inside
		std::vector<std::vector<int>> nb(NV);auto add=[&](int a,int b){auto&v=nb[a];if(std::find(v.begin(),v.end(),b)==v.end())v.push_back(b);};
		for(int f=0;f<NF;f++)for(int k=0;k<3;k++){int a=Face[f*3+k],b=Face[f*3+(k+1)%3];add(a,b);add(b,a);}
		for(int t=0;t<NT;t++)for(int a=0;a<4;a++)for(int b=0;b<4;b++)if(a!=b&&Tet[t*4+a]>=NS)add(Tet[t*4+a],Tet[t*4+b]);
		NbRow.assign(1,0);NbCol.clear();for(auto&v:nb){NbCol.insert(NbCol.end(),v.begin(),v.end());NbRow.push_back((int)NbCol.size());}
	}
	BuildRest(); return true;
}
void Solver::BuildRest()
{
	const float R=P.Radius*P.Scale; std::fill(M.begin(),M.end(),0.f); float tot=0;
	for(int t=0;t<NT;t++){const int*i=&Tet[t*4];V3 a=(Rest[i[1]]-Rest[i[0]])*R,b=(Rest[i[2]]-Rest[i[0]])*R,c=(Rest[i[3]]-Rest[i[0]])*R;
		float det=Dot(a,Cross(b,c)); V3 r0=Cross(b,c)*(1/det),r1=Cross(c,a)*(1/det),r2=Cross(a,b)*(1/det);
		float*m=TR[t].Dm; m[0]=r0.x;m[1]=r0.y;m[2]=r0.z;m[3]=r1.x;m[4]=r1.y;m[5]=r1.z;m[6]=r2.x;m[7]=r2.y;m[8]=r2.z; TR[t].Vol=det/6; tot+=det/6;
		for(int k=0;k<4;k++)M[i[k]]+=det/24;}
	const float rho=P.Mass*(1+P.Load)*P.Scale*P.Scale*P.Scale/tot; for(int i=0;i<NV;i++){M[i]=std::max(M[i]*rho,1e-5f);W[i]=1/M[i];}
	{V3 c;float m=0;for(int i=0;i<NV;i++){c+=Rest[i]*M[i];m+=M[i];}RestCom=c*(1/m);}
	BuiltScale=P.Scale;BuiltLoad=P.Load;BuiltRadius=P.Radius;
}
void Solver::Reset(const V3&C){BuildRest();for(int i=0;i<NV;i++){X[i]=Xp[i]=C+Rest[i]*(P.Radius*P.Scale);V[i]=V3();}for(auto&a:Anchors)a=Anchor();for(auto&c:Contacts)c=Contact();for(int i=0;i<9;i++)Q[i]=i%4==0;Vel=Omega=V3();std::fill(Reaction.begin(),Reaction.end(),V3());Measure();}
void Solver::Impulse(const V3&d){for(auto&v:V)v+=d;Vel+=d;}
void Solver::Rebase(const V3&o){for(auto&x:X)x+=o;for(auto&x:Xp)x+=o;for(auto&a:Anchors)a.P+=o;Com+=o;}

void Solver::SolveTet(int t,float AD,float AH,float Gamma)
{
	const int*id=&Tet[t*4]; const float*m=TR[t].Dm; V3&x0=X[id[0]],&x1=X[id[1]],&x2=X[id[2]],&x3=X[id[3]];
	const float w0=W[id[0]],w1=W[id[1]],w2=W[id[2]],w3=W[id[3]]; const float iv=1/TR[t].Vol;
	auto F=[&](V3&f0,V3&f1,V3&f2){V3 a=x1-x0,b=x2-x0,c=x3-x0; // columns of F
		f0=a*m[0]+b*m[3]+c*m[6]; f1=a*m[1]+b*m[4]+c*m[7]; f2=a*m[2]+b*m[5]+c*m[8];};
	V3 f0,f1,f2; F(f0,f1,f2);
	{ // deviatoric: C = sqrt(tr(F'F))
		float r=std::sqrt(Dot(f0,f0)+Dot(f1,f1)+Dot(f2,f2)); if(r>1e-6f){float ir=1/r;
		V3 g1=(f0*m[0]+f1*m[1]+f2*m[2])*ir,g2=(f0*m[3]+f1*m[4]+f2*m[5])*ir,g3=(f0*m[6]+f1*m[7]+f2*m[8])*ir,g0=-(g1+g2+g3);
		float w=w0*Dot(g0,g0)+w1*Dot(g1,g1)+w2*Dot(g2,g2)+w3*Dot(g3,g3); float l=-r/(w+AD*iv);
		x0+=g0*(l*w0);x1+=g1*(l*w1);x2+=g2*(l*w2);x3+=g3*(l*w3);} }
	F(f0,f1,f2);
	{ // hydrostatic: C = det F - gamma
		V3 d0=Cross(f1,f2),d1=Cross(f2,f0),d2=Cross(f0,f1); float C=Dot(f0,d0)-Gamma;
		V3 g1=d0*m[0]+d1*m[1]+d2*m[2],g2=d0*m[3]+d1*m[4]+d2*m[5],g3=d0*m[6]+d1*m[7]+d2*m[8],g0=-(g1+g2+g3);
		float w=w0*Dot(g0,g0)+w1*Dot(g1,g1)+w2*Dot(g2,g2)+w3*Dot(g3,g3); float l=-C/(w+AH*iv);
		x0+=g0*(l*w0);x1+=g1*(l*w1);x2+=g2*(l*w2);x3+=g3*(l*w3);}
}
void Solver::Step(float Dt)
{
	if(NV==0||Dt<=0)return; if(BuiltScale!=P.Scale||std::fabs(BuiltLoad-P.Load)>.01f||BuiltRadius!=P.Radius)BuildRest();
	const int n=P.Substeps; const float h=Dt/n,ih=1/h; const float mu=P.Young*(1+.6f*P.Load)/3*PA,la=P.Bulk*PA;
	const float AD=ih*ih/mu,AH=ih*ih/la,Gamma=1+mu/la; std::fill(Reaction.begin(),Reaction.end(),V3()); Peeled=0; HangForce=0;
	const float R=P.Radius*P.Scale; const float drive=std::min(1.f,Len(D.Dir));
	// anchor strength: force per vertex (kg cm/s^2) before it lets go
	const float g=P.Gravity; const float perVert=P.Mass*(1+P.Load)*P.Scale*P.Scale*P.Scale*980.f/float(NS);
	for(int s=0;s<n;s++)
	{
		V3 wDrive; float wGain=0; if(drive>0.01f&&Touching>0){V3 dir=Norm(D.Dir);wDrive=Cross(D.Up,dir)*(D.Speed*drive/R);wGain=std::min(1.f,D.Accel*1.6f*D.Roll/std::max(1.f,D.Speed)*h);}
		const float drag=1-P.Drag*h; const V3 acc=V3(0,0,-g)+ExtraAccel;
		for(int i=0;i<NV;i++){V3&v=V[i];v+=acc*h;v=v*drag; if(wGain>0){V3 want=Vel+Cross(wDrive,X[i]-Com);v+=(want-v)*wGain;} if(i<NS&&P.Wet>0){const Contact&c=Contacts[i];if(c.Valid){float d=Dot(X[i]-c.P,c.N)-P.Skin;const float reach=R*0.26f;if(d>0&&d<reach)v-=c.N*(P.Wet*c.Stick*980.f*(1-d/reach)*h);}} Xp[i]=X[i];X[i]+=v*h;}
		if(Parallel)for(int c=0;c<NC;c++){int a=ColorStart[c],b=ColorStart[c+1];if(b-a>=128){int k=(b-a+63)/64;Parallel(k,[&](int j){for(int t=a+j*64;t<std::min(b,a+(j+1)*64);t++)SolveTet(t,AD,AH,Gamma);});}else for(int t=a;t<b;t++)SolveTet(t,AD,AH,Gamma);}
		else for(int t=0;t<NT;t++)SolveTet(t,AD,AH,Gamma);
		if(P.Rigid>0){PolarRotation();float k=1-std::pow(1-std::min(.999f,P.Rigid),1.f); for(int i=0;i<NV;i++){V3 r=(Rest[i]-RestCom)*R;V3 q(Q[0]*r.x+Q[1]*r.y+Q[2]*r.z,Q[3]*r.x+Q[4]*r.y+Q[5]*r.z,Q[6]*r.x+Q[7]*r.y+Q[8]*r.z);X[i]+=(Com+q-X[i])*k;}
			// a solid lump stops as one piece: most of the deepest overlap moves the whole body, the rest is left to the points so they can still turn it and rub
			int w=-1;float dp=0;V3 wn;for(int i=0;i<NS;i++){const Contact&c=Contacts[i];if(!c.Valid)continue;const float d=Dot(X[i]-c.P-c.Vel*(h*(s+1)),c.N)-P.Skin;if(d<dp){dp=d;w=i;wn=c.N;}}
			if(w>=0){float m=0;for(int i=0;i<NV;i++)m+=M[i];const float ul=-dp*.8f*P.Rigid,lim=(std::max(0.f,-Dot(Vel,wn))+220)*h;const V3 up=wn*ul,quiet=wn*std::max(0.f,ul-lim);for(int i=0;i<NV;i++){X[i]+=up;Xp[i]+=quiet;}Reaction[w]-=up*(m*ih);}
		}
		for(int i=0;i<NS;i++)
		{
			Contact&c=Contacts[i];Anchor&a=Anchors[i]; V3 before=X[i];
			if(a.On){a.P+=c.Valid&&c.Body==a.Body?c.Vel*h:V3();a.Age+=h;}
			if(c.Valid)
			{
				V3 pp=c.P+c.Vel*(h*(s+1)); float d=Dot(X[i]-pp,c.N)-P.Skin;
				if(d<0)
				{
					X[i]-=c.N*d; const float stick=P.Stick*c.Stick;
					V3 t=X[i]-Xp[i]-c.Vel*h; t-=c.N*Dot(t,c.N); float tl=Len(t); const bool fast=tl*ih>170.f; // a hard splat slides and spreads first, then bonds as it slows
					float lim=c.Mu*P.Friction*(fast&&!a.On?0.3f:1.f)*(-d);
					if(!a.On&&!fast&&stick>0.01f){a.On=true;a.P=X[i];a.N=c.N;a.Body=c.Body;a.Age=0;}
					if(tl>1e-7f)X[i]-=t*(tl<=lim?1.f:lim/tl);
				}
			}
			if(a.On)
			{
				const float stick=P.Stick*(c.Valid?c.Stick:1.f); V3 e=X[i]-a.P; float en=Dot(e,a.N); V3 et=e-a.N*en;
				const float al=ih*ih/(perVert*3.6f*(0.5f+stick)); // adhesive spring: about 0.55 body-weights-per-vertex per cm
				float dl=-Len(e)/(W[i]+al); float force=-dl*ih*ih; const float reach=(2.f+7.f*stick)*P.Scale; // goo lets go when stretched, so edges peel instead of the whole patch cracking off
				if(stick<=0.01f||en>reach||Dot(et,et)>reach*reach*1.7f){a.On=false;Peeled++;}
				else if(Len(e)>1e-6f){X[i]+=Norm(e)*(dl*W[i]); if(en>0)HangForce+=force*en/std::max(1e-3f,Len(e))/n;}
			}
			Reaction[i]-=(X[i]-before)*(M[i]*ih);
		}
		for(int i=0;i<NV;i++)V[i]=(X[i]-Xp[i])*ih;
		RigidDamp(h);
	}
	if(P.Tension>0)Tension(Dt);
	Measure();
}
void Solver::Tension(float Dt)
{
	// two half-strength passes, moving positions only: it removes shape, not momentum
	Tmp.resize(NV);const float k=.5f*(1-std::exp(-P.Tension*Dt)),R=P.Radius*P.Scale;
	for(int it=0;it<2;it++){for(int i=0;i<NV;i++){V3 a;const int b=NbRow[i],e=NbRow[i+1];for(int j=b;j<e;j++)a+=X[NbCol[j]];Tmp[i]=e>b?a*(1.f/(e-b))-X[i]:V3();}
		for(int i=0;i<NV;i++){float g=k;const float l=Len(Tmp[i]);if(l>R*.35f)g=std::max(k,.6f);V3 d=Tmp[i]*g;if(i<NS&&Contacts[i].Valid){const Contact&c=Contacts[i];const float gap=Dot(X[i]+d-c.P,c.N)-P.Skin;if(gap<0)d-=c.N*gap;}X[i]+=d;}}
	const float cap=700;for(int i=0;i<NV;i++){V3 r=V[i]-Vel;const float l=Len(r);if(l>cap)V[i]=Vel+r*(cap/l);}
}
void Solver::RigidDamp(float h)
{
	V3 c,v;float m=0;for(int i=0;i<NV;i++){c+=X[i]*M[i];v+=V[i]*M[i];m+=M[i];}c=c*(1/m);v=v*(1/m);
	V3 L;float xx=0,yy=0,zz=0,xy=0,xz=0,yz=0;for(int i=0;i<NV;i++){V3 r=X[i]-c;L+=Cross(r,V[i]-v)*M[i];xx+=M[i]*(r.y*r.y+r.z*r.z);yy+=M[i]*(r.x*r.x+r.z*r.z);zz+=M[i]*(r.x*r.x+r.y*r.y);xy-=M[i]*r.x*r.y;xz-=M[i]*r.x*r.z;yz-=M[i]*r.y*r.z;}
	V3 a(xx,xy,xz),b(xy,yy,yz),d(xz,yz,zz);float det=Dot(a,Cross(b,d));V3 w;if(std::fabs(det)>1e-6f){V3 bc=Cross(b,d),ca=Cross(d,a),ab=Cross(a,b);w=(bc*L.x+ca*L.y+ab*L.z)*(1/det);}
	const float k=1-std::exp(-P.Jiggle*h);for(int i=0;i<NV;i++){V3 rv=v+Cross(w,X[i]-c);V[i]+=(rv-V[i])*k;}
	// goo at rest: sticky contact bleeds off the last of the quiver, only when nearly still and undriven
	if(Anchored>0&&Len(D.Dir)<.01f&&P.Stick>.3f){const float slow=1-Len(v)/45.f;if(slow>0){const float q=std::exp(-9.f*slow*std::min(1.f,Anchored/40.f)*h);for(int i=0;i<NV;i++)V[i]=V[i]*q;v=v*q;w=w*q;}}
	Com=c;Vel=v;Omega=w;
}
void Solver::PolarRotation()
{
	V3 c;float m=0;for(int i=0;i<NV;i++){c+=X[i]*M[i];m+=M[i];}Com=c*(1/m);float A[9]={0};
	for(int i=0;i<NV;i++){V3 r=X[i]-Com;const V3&q=Rest[i];float w=M[i];A[0]+=w*r.x*q.x;A[1]+=w*r.x*q.y;A[2]+=w*r.x*q.z;A[3]+=w*r.y*q.x;A[4]+=w*r.y*q.y;A[5]+=w*r.y*q.z;A[6]+=w*r.z*q.x;A[7]+=w*r.z*q.y;A[8]+=w*r.z*q.z;}
	// warm-started rotation extraction (Muller 2016)
	V3 r0(Q[0],Q[3],Q[6]),r1(Q[1],Q[4],Q[7]),r2(Q[2],Q[5],Q[8]);V3 a0(A[0],A[3],A[6]),a1(A[1],A[4],A[7]),a2(A[2],A[5],A[8]);
	for(int it=0;it<8;it++){V3 w=Cross(r0,a0)+Cross(r1,a1)+Cross(r2,a2);float s=1/(std::fabs(Dot(r0,a0)+Dot(r1,a1)+Dot(r2,a2))+1e-9f);w=w*s;float l=Len(w);if(l<1e-6f)break;V3 ax=w*(1/l);float C=std::cos(l),S=std::sin(l);auto rot=[&](V3&v){v=v*C+Cross(ax,v)*S+ax*(Dot(ax,v)*(1-C));};rot(r0);rot(r1);rot(r2);}
	r0=Norm(r0);r1=Norm(r1-r0*Dot(r0,r1));r2=Cross(r0,r1);
	Q[0]=r0.x;Q[3]=r0.y;Q[6]=r0.z;Q[1]=r1.x;Q[4]=r1.y;Q[7]=r1.z;Q[2]=r2.x;Q[5]=r2.y;Q[8]=r2.z;
}
void Solver::Measure()
{
	PolarRotation();float vol=0,rv=0;for(int t=0;t<NT;t++){const int*i=&Tet[t*4];vol+=Dot(X[i[1]]-X[i[0]],Cross(X[i[2]]-X[i[0]],X[i[3]]-X[i[0]]))/6;rv+=TR[t].Vol;}VolumeRatio=vol/rv;
	Touching=Anchored=0;V3 n;MaxStretch=0;const float R=P.Radius*P.Scale;for(int i=0;i<NS;i++){if(Anchors[i].On){Anchored++;n+=Anchors[i].N;}const Contact&c=Contacts[i];if(Anchors[i].On||(c.Valid&&Dot(X[i]-c.P,c.N)<P.Skin+1.f)){Touching++;if(!Anchors[i].On)n+=c.N;}MaxStretch=std::max(MaxStretch,Len(X[i]-Com)/R);}
	SupportN=Touching?Norm(n):V3(0,0,1);
}
void Solver::Skin(std::vector<V3>&O,std::vector<V3>&N)const
{
	O.resize(NK);N.assign(NK,V3());
	for(int i=0;i<NK;i++){V3 p;int best=-1;float bw=0;for(int k=SkRow[i];k<SkRow[i+1];k++){p+=X[SkCol[k]]*SkW[k];if(Contacts[SkCol[k]].Valid&&SkW[k]>bw){bw=SkW[k];best=SkCol[k];}}
		if(best>=0){const Contact&c=Contacts[best];float d=Dot(p-c.P,c.N)-0.15f;if(d<0&&d>-P.Radius*.25f)p-=c.N*d;}O[i]=p;}
	for(int t=0;t<NKT;t++){const int*f=&SkinTri[t*3];V3 q=Cross(O[f[1]]-O[f[0]],O[f[2]]-O[f[0]]);N[f[0]]+=q;N[f[1]]+=q;N[f[2]]+=q;}
	for(auto&q:N)q=Norm(q);
}
void Field::Build(const std::vector<V3>&P,const std::vector<V3>&Nm)
{
	V3 lo=P[0],hi=P[0];for(auto&p:P){lo=V3(std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z));hi=V3(std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z));}
	const float ext=std::max(hi.x-lo.x,std::max(hi.y-lo.y,hi.z-lo.z));const V3 c=(lo+hi)*.5f;auto fit=[&](float e){return (e*1.06f+3.f)/(N-1);};Cell=V3(fit(hi.x-lo.x),fit(hi.y-lo.y),fit(hi.z-lo.z));Min=c-Cell*((N-1)*.5f); // each axis fits the body, so a puddle keeps a crisp thin rim
	// Exact nearest skin vertex per cell: gather candidates per 4x4x4 block, then test cells against those only. Parallel over blocks, so it finishes inside the frame.
	const int BN=(N+3)/4;D.assign(N*N*N,0.f);auto ix=[&](int x,int y,int z){return x+N*(y+N*z);};const float diag=Len(Cell)*1.5f;const float sp=ext*.022f;const int np=(int)P.size();
	auto block=[&](int b){const int bx=b%BN,by=(b/BN)%BN,bz=b/(BN*BN);const V3 m=Min+V3((bx*4+1.5f)*Cell.x,(by*4+1.5f)*Cell.y,(bz*4+1.5f)*Cell.z);thread_local std::vector<float> qs;thread_local std::vector<int> cs;qs.resize(np);cs.resize(np);float*q=qs.data();int*cand=cs.data();const V3*pp=P.data();float best=1e18f;const float mx=m.x,my=m.y,mz=m.z;
		for(int v=0;v<np;v+=4){const float dx=pp[v].x-mx,dy=pp[v].y-my,dz=pp[v].z-mz;const float d=dx*dx+dy*dy+dz*dz;q[v]=d;best=d<best?d:best;}
		const float near_=std::sqrt(best);const bool close=near_<diag*2.2f;const float lim=near_+2*diag+.01f;const float l2=lim*lim;int nc=0; // only blocks near the skin need every vertex
		if(close){for(int v=0;v<np;v++){const float dx=pp[v].x-mx,dy=pp[v].y-my,dz=pp[v].z-mz;cand[nc]=v;nc+=(dx*dx+dy*dy+dz*dz)<l2;}}else for(int v=0;v<np;v+=4){cand[nc]=v;nc+=q[v]<l2;}
		const int step=std::max(1,nc/(close?320:56));
		for(int z=bz*4;z<std::min(N,bz*4+4);z++)for(int y=by*4;y<std::min(N,by*4+4);y++)for(int x=bx*4;x<std::min(N,bx*4+4);x++){const V3 g=Min+V3(x*Cell.x,y*Cell.y,z*Cell.z);float bd=1e18f;int bv=0;for(int k=0;k<nc;k+=step){const int v=cand[k];const float dx=pp[v].x-g.x,dy=pp[v].y-g.y,dz=pp[v].z-g.z;const float dd=dx*dx+dy*dy+dz*dz;if(dd<bd){bd=dd;bv=v;}}
			const float pl=Dot(g-P[bv],Nm[bv]),eu=std::sqrt(bd);const float t=std::min(1.f,eu/(sp*3));D[ix(x,y,z)]=pl*(1-t)+(pl<0?-eu:eu)*t;}};
	if(Parallel)Parallel(BN*BN*BN,block);else for(int b=0;b<BN*BN*BN;b++)block(b);
	std::vector<float> B=D; // one soft pass keeps refraction outlines clean
	const int st[3]={1,N,N*N};for(int ax=0;ax<3;ax++){for(int z=0;z<N;z++)for(int y=0;y<N;y++)for(int x=0;x<N;x++){int g3[3]={x,y,z};int i=ix(x,y,z);B[i]=(g3[ax]>0&&g3[ax]<N-1)?D[i]*.5f+.25f*(D[i-st[ax]]+D[i+st[ax]]):D[i];}D.swap(B);}
}
}
