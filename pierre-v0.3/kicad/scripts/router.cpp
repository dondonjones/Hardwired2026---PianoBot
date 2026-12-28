// Small two-layer grid router for the Pierre logic nets (negotiated congestion, 0.1 mm grid).
// stdin: board items written by route.py; stdout: tracks and vias. Build: g++ -O2 -o router router.cpp
#include <bits/stdc++.h>
using namespace std;
const int N=1001; const double G=0.1, CLR=0.2, VR=0.3;
struct Shape{int kind,net;bool l[2];double x1,y1,x2,y2,r,hw,hh,ang;}; // 0 capsule, 1 rotated rect, 2 keepout rect, 3 no via (own pads too: no via-in-pad)
struct Pin{double x,y;bool l[2];};
vector<Shape> S; map<int,vector<Pin>> P; map<int,double> HW;
inline int id(int l,int x,int y){return (l*N+y)*N+x;}
double dist(const Shape&s,double x,double y){
  if(s.kind==0){double dx=s.x2-s.x1,dy=s.y2-s.y1,L=dx*dx+dy*dy,t=L?max(0.,min(1.,((x-s.x1)*dx+(y-s.y1)*dy)/L)):0;return hypot(x-s.x1-t*dx,y-s.y1-t*dy)-s.r;}
  double c=cos(s.ang),q=sin(s.ang),dx=x-s.x1,dy=y-s.y1,u=fabs(dx*c+dy*q)-s.hw,v=fabs(-dx*q+dy*c)-s.hh;
  return hypot(max(u,0.),max(v,0.))+min(max(u,v),0.);}
int main(){
  string k; double GS=0;
  while(cin>>k){
    if(k=="net"){int n;double w;cin>>n>>w;HW[n]=w/2;}
    else if(k=="pin"){int n;Pin p;cin>>n>>p.x>>p.y>>p.l[0]>>p.l[1];P[n].push_back(p);}
    else{Shape s{};s.kind=k=="cap"?0:k=="rect"?1:k=="novia"?3:2;cin>>s.net>>s.l[0]>>s.l[1];
      if(s.kind==0)cin>>s.x1>>s.y1>>s.x2>>s.y2>>s.r; else{cin>>s.x1>>s.y1>>s.hw>>s.hh>>s.ang;} S.push_back(s);}
  }
  vector<double> R={0.125,0.25,VR};                     // copper radius classes: signal, 5 V, via
  auto cls=[&](int n){return HW[n]>0.2?1:0;};
  const int M=2*N*N; vector<vector<int>> own(3,vector<int>(M,-1));   // -1 free, -2 blocked for all, n = only net n
  for(auto&s:S)for(int c=0;c<3;c++){
    if(s.kind==3&&c<2)continue;
    double g=s.kind>=2?R[c]+(s.kind==3?0.06:0):R[c]+CLR+1e-6, ext=(s.kind==0?s.r:hypot(s.hw,s.hh))+g+0.1;
    int x0=max(0.,floor((min(s.x1,s.kind?s.x1:s.x2)-ext)/G)),x1=min(N-1.,ceil((max(s.x1,s.kind?s.x1:s.x2)+ext)/G));
    int y0=max(0.,floor((min(s.y1,s.kind?s.y1:s.y2)-ext)/G)),y1=min(N-1.,ceil((max(s.y1,s.kind?s.y1:s.y2)+ext)/G));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)if(dist(s,x*G,y*G)<g)for(int l=0;l<2;l++)if(s.l[l]){
      int&o=own[c][id(l,x,y)];int n=s.kind>=2?-2:s.net;o=(o==-1||o==n)?n:-2;}}
  for(int c=0;c<3;c++)for(int l=0;l<2;l++)for(int y=0;y<N;y++)for(int x=0;x<N;x++){double e=min(min(x,y),min(N-1-x,N-1-y))*G;if(e<0.5+R[c])own[c][id(l,x,y)]=-2;}
  vector<vector<short>> occ(3,vector<short>(M,0)); vector<vector<float>> hist(3,vector<float>(M,0));
  struct Path{vector<int> c;}; map<int,vector<Path>> route;
  auto mark=[&](int n,int d){double r0=HW[n];set<int> seen[2];vector<pair<int,bool>> cells;
    for(auto&p:route[n])for(size_t i=0;i<p.c.size();i++){int a=p.c[i];bool v=(i&&abs(p.c[i-1]-a)==N*N)||(i+1<p.c.size()&&abs(p.c[i+1]-a)==N*N);cells.push_back({a,v});}
    for(int c=0;c<3;c++){static vector<char> t(M);vector<int> hit;
      for(auto[a,v]:cells){double r=(v?VR:r0)+CLR+R[c]-1e-6;int q=ceil(r/G),l=a/(N*N),y=a/N%N,x=a%N;
        for(int dy=-q;dy<=q;dy++)for(int dx=-q;dx<=q;dx++){int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=N||Y>=N||hypot(dx,dy)*G>=r)continue;int b=id(l,X,Y);if(!t[b]){t[b]=1;hit.push_back(b);}}}
      for(int b:hit){t[b]=0;occ[c][b]+=d;}}};
  vector<float> gs(M);vector<int> from(M),st(M,0);int stamp=0;double pf=0.5;
  auto run=[&](int n){auto&pins=P[n];int c=cls(n);route[n].clear();vector<int> tree;vector<char> done(pins.size(),0);
    auto cell=[&](const Pin&p,int l){return id(l,lround(p.x/G),lround(p.y/G));};
    for(int l=0;l<2;l++)if(pins[0].l[l])tree.push_back(cell(pins[0],l)); done[0]=1;double cx=pins[0].x,cy=pins[0].y;
    for(size_t it=1;it<pins.size();it++){int b=-1;double bd=1e9;
      for(size_t i=0;i<pins.size();i++)if(!done[i])for(int a:tree){double d=hypot(pins[i].x-(a%N)*G,pins[i].y-(a/N%N)*G);if(d<bd){bd=d;b=i;}}
      done[b]=1;int tx=lround(pins[b].x/G),ty=lround(pins[b].y/G);
      auto h=[&](int a){int dx=abs(a%N-tx),dy=abs(a/N%N-ty);return (float)(max(dx,dy)+0.414*min(dx,dy));};
      stamp++;priority_queue<pair<float,int>,vector<pair<float,int>>,greater<>> q;
      for(int a:tree){st[a]=stamp;gs[a]=0;from[a]=-1;q.push({h(a),a});}
      int end=-1;
      while(!q.empty()){auto[f,a]=q.top();q.pop();if(f>gs[a]+h(a)+1e-3)continue;int l=a/(N*N),x=a%N,y=a/N%N;
        if(x==tx&&y==ty&&pins[b].l[l]){end=a;break;}
        auto rel=[&](int e,int k,double step){int o=own[k][e];if(o==-2||(o>=0&&o!=n))return;
          double w=step*(1+hist[k][e]+pf*occ[k][e]);float ng=gs[a]+w;if(st[e]!=stamp||ng<gs[e]-1e-4){st[e]=stamp;gs[e]=ng;from[e]=a;q.push({ng+h(e),e});}};
        for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++)if(dx||dy){int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=N||Y>=N)continue;rel(id(l,X,Y),c,(dx&&dy?1.414:1)*(l?1.6:1));}
        int e=id(1-l,x,y);int o2=own[2][a];if(!(o2==-2||(o2>=0&&o2!=n)))rel(e,2,30+0.5*30*pf*occ[2][a]);
      }
      if(end<0){fprintf(stderr,"no path net %d pin %d\n",n,b);continue;}
      Path p;for(int a=end;a>=0;a=from[a])p.c.push_back(a);for(int a:p.c)tree.push_back(a);route[n].push_back(p);}};
  auto bad=[&](int n){int c=cls(n);double t=0;for(auto&p:route[n])for(size_t i=0;i<p.c.size();i++){int a=p.c[i];bool v=(i&&abs(p.c[i-1]-a)==N*N)||(i+1<p.c.size()&&abs(p.c[i+1]-a)==N*N);if(occ[v?2:c][a]>1){t++;hist[v?2:c][a]+=0.4;}}return t;};
  vector<int> order;for(auto&x:P)if(x.second.size()>1)order.push_back(x.first);
  auto len=[&](int n){double a=1e9,b=-1e9,c=1e9,d=-1e9;for(auto&p:P[n]){a=min(a,p.x);b=max(b,p.x);c=min(c,p.y);d=max(d,p.y);}return b-a+d-c;};
  sort(order.begin(),order.end(),[&](int a,int b){return len(a)<len(b);});
  for(int n:order){run(n);mark(n,1);}
  for(int it=0;it<120;it++){vector<int> r;for(int n:order)if(bad(n)>0)r.push_back(n);fprintf(stderr,"%d:%zu ",it,r.size());if(r.empty())break;
    pf=min(200.,pf*1.25);for(int n:r){mark(n,-1);run(n);mark(n,1);}}
  for(int n:order)for(auto&p:route[n]){size_t i=0;while(i+1<p.c.size()){int d=p.c[i+1]-p.c[i];size_t j=i+1;
      if(abs(d)==N*N){printf("via %d %.2f %.2f\n",n,p.c[i]%N*G,p.c[i]/N%N*G);i=j;continue;}
      while(j+1<p.c.size()&&p.c[j+1]-p.c[j]==d)j++;
      printf("seg %d %d %.3f %.2f %.2f %.2f %.2f\n",n,p.c[i]/(N*N),2*HW[n],p.c[i]%N*G,p.c[i]/N%N*G,p.c[j]%N*G,p.c[j]/N%N*G);i=j;}}
}
