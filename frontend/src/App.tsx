import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

function App() {
  return (
    <div className="min-h-screen bg-background">
      <header className="border-b">
        <div className="max-w-7xl mx-auto p-4">
          <h1 className="text-3xl font-bold">🔌 HackGrid</h1>
          <p className="text-muted-foreground mt-1">해커톤 전력 관리 & 네트워킹 대시보드</p>
        </div>
      </header>

      <main className="p-4 max-w-7xl mx-auto">
        <Tabs defaultValue="overview" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="overview">📊 개요</TabsTrigger>
            <TabsTrigger value="power">⚡ 전력</TabsTrigger>
            <TabsTrigger value="networking">🤝 네트워킹</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-4 mt-4">
            <div className="grid grid-cols-3 gap-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    참가자 수
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold">12</div>
                  <p className="text-xs text-muted-foreground mt-1">등록됨</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    현재 전력
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold">1,240W</div>
                  <p className="text-xs text-muted-foreground mt-1">/ 5,000W (24.8%)</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    경고
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-3xl font-bold text-yellow-600">0</div>
                  <p className="text-xs text-muted-foreground mt-1">활성 경고</p>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="power" className="space-y-4 mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex justify-between items-center">
                  <span>A구역 1번 콘센트</span>
                  <Badge variant="secondary">45%</Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>675W / 1500W</span>
                  <span className="font-mono">45.0%</span>
                </div>
                <Progress value={45} className="h-2" />
                <div className="flex flex-wrap gap-2 mt-4">
                  <Badge variant="outline">MacBook Pro (60W)</Badge>
                  <Badge variant="outline">Monitor (30W)</Badge>
                  <Badge variant="outline">Charger (15W)</Badge>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex justify-between items-center">
                  <span>A구역 2번 콘센트</span>
                  <Badge variant="secondary">72%</Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>1080W / 1500W</span>
                  <span className="font-mono">72.0%</span>
                </div>
                <Progress value={72} className="h-2" />
              </CardContent>
            </Card>

            <Alert>
              <AlertDescription>
                ✅ 전력 상태 정상입니다.
              </AlertDescription>
            </Alert>
          </TabsContent>

          <TabsContent value="networking" className="space-y-4 mt-4">
            <Card>
              <CardHeader>
                <CardTitle>참가자 매칭</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Card className="border-l-4 border-blue-500">
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg">김지수</CardTitle>
                        <p className="text-sm text-muted-foreground">프론트엔드 개발자</p>
                      </div>
                      <Badge>92점</Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <p className="text-sm text-muted-foreground">
                      React/TypeScript 경험이 있고 AI/ML에 관심이 많아 좋은 매칭입니다.
                    </p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      <Badge variant="secondary" className="text-xs">React</Badge>
                      <Badge variant="secondary" className="text-xs">TypeScript</Badge>
                      <Badge variant="secondary" className="text-xs">UI/UX</Badge>
                    </div>
                    <Button size="sm" className="mt-3 w-full">
                      이 사람과 대화하기
                    </Button>
                  </CardContent>
                </Card>

                <Card className="border-l-4 border-blue-500">
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg">이준호</CardTitle>
                        <p className="text-sm text-muted-foreground">백엔드 개발자</p>
                      </div>
                      <Badge>85점</Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <p className="text-sm text-muted-foreground">
                      Python/FastAPI를 다루고 있으며 클라우드 아키텍처에 관심 있습니다.
                    </p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      <Badge variant="secondary" className="text-xs">Python</Badge>
                      <Badge variant="secondary" className="text-xs">FastAPI</Badge>
                      <Badge variant="secondary" className="text-xs">AWS</Badge>
                    </div>
                    <Button size="sm" className="mt-3 w-full">
                      이 사람과 대화하기
                    </Button>
                  </CardContent>
                </Card>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  )
}

export default App
