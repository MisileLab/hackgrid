import { useEffect, useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import PowerDashboard from '@/components/PowerDashboard'
import NetworkingPanel from '@/components/NetworkingPanel'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

function App() {
  const [participantsCount, setParticipantsCount] = useState<number>(0)
  const [totalWatts, setTotalWatts] = useState<number>(0)
  const [maxWatts, setMaxWatts] = useState<number>(0)
  const [alertsCount, setAlertsCount] = useState<number>(0)
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date())
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false)
  const [activeTab, setActiveTab] = useState<'power' | 'networking'>('power')

  const fetchSummary = useCallback(async () => {
    setIsRefreshing(true)
    try {
      const [participantsRes, outletsRes, alertsRes] = await Promise.all([
        fetch('/api/participants/').catch(() => null),
        fetch('/api/outlets/').catch(() => null),
        fetch('/api/power/alerts').catch(() => null)
      ])

      if (participantsRes?.ok) {
        const pData = await participantsRes.json()
        setParticipantsCount(pData.participants?.length || 0)
      }

      if (alertsRes?.ok) {
        const aData = await alertsRes.json()
        setAlertsCount(aData.alerts?.length || 0)
      }

      if (outletsRes?.ok) {
        const oData = await outletsRes.json()
        const outlets = oData.outlets || []
        
        let curW = 0
        let maxW = 0

        await Promise.all(
          outlets.map(async (o: { id: string }) => {
            try {
              const sRes = await fetch(`/api/outlets/${o.id}/status`)
              if (sRes.ok) {
                const sData = await sRes.json()
                curW += sData.current_watts || 0
                maxW += sData.max_watts || 0
              }
            } catch {
              // skip individual outlet error
            }
          })
        )

        setTotalWatts(curW)
        setMaxWatts(maxW)
      }
      
      setLastUpdated(new Date())
    } catch (err) {
    } finally {
      setIsRefreshing(false)
    }
  }, [])

  useEffect(() => {
    fetchSummary()
    // Auto refresh every 15 seconds for real-time feel
    const interval = setInterval(fetchSummary, 15000)
    return () => clearInterval(interval)
  }, [fetchSummary])

  const powerUtilization = maxWatts > 0 ? (totalWatts / maxWatts) * 100 : 0
  const isOverloaded = powerUtilization >= 80

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 font-sans selection:bg-blue-500/20">
      {/* Header */}
      <header className="border-b border-blue-100 dark:border-blue-900/30 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl sticky top-0 z-50 shadow-sm">
        <div className="max-w-7xl mx-auto p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight bg-gradient-to-r from-blue-700 to-blue-500 dark:from-blue-400 dark:to-blue-300 bg-clip-text text-transparent">
              🔌 HackGrid
            </h1>
            <p className="text-muted-foreground mt-1 text-sm font-medium">
              해커톤 전력 관리 & 네트워킹 통합 대시보드
            </p>
          </div>
          
          <div className="flex items-center gap-3 bg-white dark:bg-muted/30 px-4 py-2 rounded-full border shadow-sm">
            <div className="relative flex h-3 w-3">
              <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${isRefreshing ? 'bg-blue-400' : 'bg-emerald-400'}`}></span>
              <span className={`relative inline-flex rounded-full h-3 w-3 ${isRefreshing ? 'bg-blue-500' : 'bg-emerald-500'}`}></span>
            </div>
            <div className="flex flex-col">
              <span className="text-xs font-bold tracking-wide text-foreground uppercase leading-none">
                {isRefreshing ? 'Syncing...' : 'Live System'}
              </span>
              <span className="text-[10px] text-muted-foreground leading-none mt-0.5">
                Updated: {lastUpdated.toLocaleTimeString()}
              </span>
            </div>
          </div>
        </div>
      </header>

      <main className="p-4 sm:p-6 max-w-7xl mx-auto space-y-8">
        {/* Overall Status Summary Section */}
        <section>
          <div className="flex items-center gap-2 mb-4">
            <h2 className="text-lg font-bold tracking-tight">전체 현황 요약</h2>
            <div className="h-px flex-1 bg-border/50 ml-2" />
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 lg:gap-6">
            <Card className="border border-blue-100/50 dark:border-blue-900/20 shadow-sm bg-white dark:bg-slate-900/50 relative overflow-hidden group hover:shadow-md hover:border-blue-200 dark:hover:border-blue-800 transition-all">
              <div className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-semibold text-muted-foreground flex items-center justify-between">
                  참가자 수
                  <span className="text-blue-600 bg-blue-50 dark:bg-blue-900/30 dark:text-blue-400 px-2 py-0.5 rounded-full text-xs font-bold tracking-wide">Networking</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-4xl font-black tracking-tighter">{participantsCount}</div>
                <p className="text-sm text-muted-foreground mt-1 font-medium">등록된 해커톤 참가자</p>
              </CardContent>
            </Card>

            <Card className="border border-blue-100/50 dark:border-blue-900/20 shadow-sm bg-white dark:bg-slate-900/50 relative overflow-hidden group hover:shadow-md hover:border-blue-200 dark:hover:border-blue-800 transition-all">
              <div className="absolute inset-0 bg-gradient-to-br from-amber-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-semibold text-muted-foreground flex items-center justify-between">
                  전체 전력 부하
                  <span className={`${isOverloaded ? 'text-red-600 bg-red-50 dark:bg-red-900/30 dark:text-red-400' : 'text-amber-600 bg-amber-50 dark:bg-amber-900/30 dark:text-amber-400'} px-2 py-0.5 rounded-full text-xs font-bold tracking-wide transition-colors`}>
                    Power
                  </span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-baseline gap-2">
                  <div className="text-4xl font-black tracking-tighter">{totalWatts.toLocaleString()}</div>
                  <div className="text-sm text-muted-foreground font-semibold">/ {maxWatts.toLocaleString()}W</div>
                </div>
                <Progress 
                  value={powerUtilization} 
                  className="h-1.5 mt-3" 

                />
                <p className="text-sm mt-2 font-medium flex justify-between">
                  <span className="text-muted-foreground">사용률</span>
                  <span className={isOverloaded ? "text-red-600 font-bold" : "text-foreground"}>
                    {powerUtilization.toFixed(1)}%
                  </span>
                </p>
              </CardContent>
            </Card>

            <Card className={`border shadow-sm relative overflow-hidden group transition-all ${alertsCount > 0 ? 'bg-red-50/50 dark:bg-red-950/20 border-red-200 dark:border-red-900/50 hover:border-red-300 hover:shadow-red-500/10' : 'bg-white dark:bg-slate-900/50 border-blue-100/50 dark:border-blue-900/20 hover:border-blue-200'} hover:shadow-md`}>
              <div className="absolute inset-0 bg-gradient-to-br from-red-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-semibold text-muted-foreground flex items-center justify-between">
                  시스템 경고
                  <span className="text-red-600 bg-red-50 dark:bg-red-900/30 dark:text-red-400 px-2 py-0.5 rounded-full text-xs font-bold tracking-wide">Alerts</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className={`text-4xl font-black tracking-tighter ${alertsCount > 0 ? 'text-red-600' : 'text-zinc-400 dark:text-zinc-600'}`}>
                  {alertsCount}
                </div>
                <p className="text-sm text-muted-foreground mt-1 font-medium">활성화된 위험/과부하 경고</p>
              </CardContent>
            </Card>
          </div>
        </section>

        <section>
          <Card className="border border-blue-100/50 dark:border-blue-900/30 bg-white dark:bg-slate-900/50 shadow-sm">
            <CardHeader className="pb-3">
              <CardTitle className="text-base font-bold">빠른 작업</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              <Button
                variant={activeTab === 'power' ? 'default' : 'outline'}
                onClick={() => setActiveTab('power')}
              >
                ⚡ 전력 탭으로 이동
              </Button>
              <Button
                variant={activeTab === 'networking' ? 'default' : 'outline'}
                onClick={() => setActiveTab('networking')}
              >
                🤝 네트워킹 탭으로 이동
              </Button>
              <Button variant="outline" onClick={fetchSummary} disabled={isRefreshing}>
                {isRefreshing ? '동기화 중...' : '지금 새로고침'}
              </Button>
            </CardContent>
          </Card>
        </section>

        {/* Workspace Tabs */}
        <section>
          <Tabs
            value={activeTab}
            onValueChange={(value: string) =>
              setActiveTab(value === 'networking' ? 'networking' : 'power')
            }
            className="w-full"
          >
            <TabsList className="inline-flex h-12 items-center justify-center rounded-xl bg-blue-50/50 dark:bg-slate-900/50 p-1 text-muted-foreground mb-6 max-w-md w-full border border-blue-100 dark:border-blue-900/30">
              <TabsTrigger 
                value="power" 
                className="inline-flex items-center justify-center whitespace-nowrap rounded-lg px-4 py-2 text-sm font-bold ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-white dark:data-[state=active]:bg-slate-800 data-[state=active]:text-blue-700 dark:data-[state=active]:text-blue-400 data-[state=active]:shadow-sm w-full"
              >
                ⚡ 전력 모니터링
              </TabsTrigger>
              <TabsTrigger 
                value="networking" 
                className="inline-flex items-center justify-center whitespace-nowrap rounded-lg px-4 py-2 text-sm font-bold ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 data-[state=active]:bg-white dark:data-[state=active]:bg-slate-800 data-[state=active]:text-blue-700 dark:data-[state=active]:text-blue-400 data-[state=active]:shadow-sm w-full"
              >
                🤝 네트워킹 (팀 빌딩)
              </TabsTrigger>
            </TabsList>

            <TabsContent value="power" className="m-0 focus-visible:outline-none focus-visible:ring-0 animate-in fade-in-50 duration-500">
              <PowerDashboard />
            </TabsContent>

            <TabsContent value="networking" className="m-0 focus-visible:outline-none focus-visible:ring-0 animate-in fade-in-50 duration-500">
              <NetworkingPanel />
            </TabsContent>
          </Tabs>
        </section>
      </main>
    </div>
  )
}

export default App
