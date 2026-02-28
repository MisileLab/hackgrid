import { useEffect, useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

// --- Types ---

interface Outlet {
  id: string
  name: string
  zone: string
  max_watts: number
  created_at: string
}

interface DeviceStatus {
  id: string
  name: string
  type: string
  watts: number
}

interface OutletStatus {
  outlet_id: string
  current_watts: number
  max_watts: number
  utilization: number
  is_overloaded: boolean
  devices: DeviceStatus[]
}

interface PowerAlert {
  outlet_id: string
  outlet_name: string
  level: 'warning' | 'critical'
  message: string
  utilization: number
  current_watts: number
  max_watts: number
  timestamp: string
}

interface Recommendation {
  recommendations: string[]
  explanation: string
}

interface EmergencyOutletState {
  outlet_id: string
  current_watts: number
  max_watts: number
  utilization: number
  predicted_breach_minutes: number | null
  trend: 'increasing' | 'stable' | 'decreasing' | string
  last_update: string
  has_alert: boolean
}

interface EmergencyStatus {
  has_alerts: boolean
  outlets: EmergencyOutletState[]
}

// --- Component ---

export default function PowerDashboard() {
  const [outlets, setOutlets] = useState<Outlet[]>([])
  const [statuses, setStatuses] = useState<Record<string, OutletStatus>>({})
  const [alerts, setAlerts] = useState<PowerAlert[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  // Device add form
  const [deviceName, setDeviceName] = useState('')
  const [deviceType, setDeviceType] = useState('laptop')
  const [deviceWatts, setDeviceWatts] = useState('')
  const [deviceOutletId, setDeviceOutletId] = useState('')
  const [addingDevice, setAddingDevice] = useState(false)

  // Gemini recommendations
  const [recommendations, setRecommendations] = useState<Record<string, Recommendation>>({})
  const [loadingRec, setLoadingRec] = useState<Record<string, boolean>>({})
  const [emergencyStatus, setEmergencyStatus] = useState<EmergencyStatus>({ has_alerts: false, outlets: [] })

  const fetchData = useCallback(async () => {
    try {
      setError(null)

      const [outletsRes, alertsRes, emergencyRes] = await Promise.all([
        fetch('/api/outlets/'),
        fetch('/api/power/alerts'),
        fetch('/api/emergency/status').catch(() => null),
      ])

      if (!outletsRes.ok) throw new Error('콘센트 목록을 불러올 수 없습니다.')
      if (!alertsRes.ok) throw new Error('경고 정보를 불러올 수 없습니다.')

      const outletsData = await outletsRes.json()
      const alertsData = await alertsRes.json()

      setOutlets(outletsData.outlets ?? [])
      setAlerts(alertsData.alerts ?? [])

      // Fetch status for each outlet
      const statusMap: Record<string, OutletStatus> = {}
      await Promise.all(
        (outletsData.outlets ?? []).map(async (o: Outlet) => {
          try {
            const res = await fetch(`/api/outlets/${o.id}/status`)
            if (res.ok) {
              statusMap[o.id] = await res.json()
            }
          } catch {
            // skip individual failures
          }
        }),
      )
      setStatuses(statusMap)

      if (emergencyRes?.ok) {
        const emergencyData: EmergencyStatus = await emergencyRes.json()
        const sortedOutlets = [...(emergencyData.outlets ?? [])].sort((a, b) => {
          if (a.has_alert !== b.has_alert) return a.has_alert ? -1 : 1
          const aPred = a.predicted_breach_minutes ?? Number.MAX_SAFE_INTEGER
          const bPred = b.predicted_breach_minutes ?? Number.MAX_SAFE_INTEGER
          return aPred - bPred
        })
        setEmergencyStatus({ has_alerts: emergencyData.has_alerts, outlets: sortedOutlets })
      } else {
        setEmergencyStatus({ has_alerts: false, outlets: [] })
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'API 요청에 실패했습니다.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 4000)
    return () => clearInterval(interval)
  }, [fetchData])

  // --- Handlers ---

  async function handleAddDevice(e: React.FormEvent) {
    e.preventDefault()
    if (!deviceName || !deviceWatts || !deviceOutletId) return
    setAddingDevice(true)
    setError(null)
    try {
      const res = await fetch('/api/devices/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: deviceName,
          type: deviceType,
          watts: Number(deviceWatts),
          outlet_id: deviceOutletId,
        }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => null)
        throw new Error(body?.detail ?? '기기 등록에 실패했습니다.')
      }
      setDeviceName('')
      setDeviceWatts('')
      await fetchData()
    } catch (e) {
      setError(e instanceof Error ? e.message : '기기 등록에 실패했습니다.')
    } finally {
      setAddingDevice(false)
    }
  }

  async function handleDeleteDevice(deviceId: string) {
    setError(null)
    try {
      const res = await fetch(`/api/devices/${deviceId}`, { method: 'DELETE' })
      if (!res.ok && res.status !== 204) {
        throw new Error('기기 삭제에 실패했습니다.')
      }
      await fetchData()
    } catch (e) {
      setError(e instanceof Error ? e.message : '기기 삭제에 실패했습니다.')
    }
  }

  async function handleGetRecommendation(outletId: string) {
    setLoadingRec((prev) => ({ ...prev, [outletId]: true }))
    setError(null)
    try {
      const res = await fetch('/api/power/recommend', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ outlet_id: outletId }),
      })
      if (!res.ok) {
        const body = await res.json().catch(() => null)
        throw new Error(body?.detail ?? 'AI 추천을 불러올 수 없습니다.')
      }
      const data: Recommendation = await res.json()
      setRecommendations((prev) => ({ ...prev, [outletId]: data }))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'AI 추천을 불러올 수 없습니다.')
    } finally {
      setLoadingRec((prev) => ({ ...prev, [outletId]: false }))
    }
  }

  // --- Helpers ---

  function utilizationPercent(util: number): string {
    return `${(util * 100).toFixed(1)}%`
  }

  function utilizationBadgeVariant(util: number) {
    if (util >= 1.0) return 'destructive' as const
    if (util >= 0.8) return 'destructive' as const
    return 'secondary' as const
  }

  function outletBorderClass(util: number): string {
    if (util >= 1.0) return 'border-red-600 border-2'
    if (util >= 0.8) return 'border-yellow-500 border-2'
    return ''
  }

  // --- Render ---

  if (loading) {
    return (
      <div className="space-y-4">
        <p className="text-muted-foreground text-center py-8">전력 데이터를 불러오는 중...</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Card className={`border ${emergencyStatus.has_alerts ? 'border-red-400 bg-red-50/40 dark:bg-red-950/20' : 'border-blue-200/60 bg-blue-50/30 dark:bg-slate-900/40'}`}>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center justify-between gap-3 text-base">
            <span>시뮬레이터 + 예측 상태</span>
            <Badge variant={emergencyStatus.outlets.length > 0 ? 'default' : 'secondary'}>
              {emergencyStatus.outlets.length > 0 ? '연결됨' : '대기 중'}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {emergencyStatus.outlets.length === 0 ? (
            <p className="text-sm text-muted-foreground">시뮬레이터 데이터 수신 대기 중입니다. 연결되면 예측이 즉시 표시됩니다.</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
              {emergencyStatus.outlets.map((outlet) => (
                <div key={outlet.outlet_id} className={`rounded-lg border p-3 ${outlet.has_alert ? 'border-red-400 bg-red-50/60 dark:bg-red-950/20' : 'border-slate-200 dark:border-slate-700'}`}>
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold truncate">{outlet.outlet_id}</p>
                    <Badge variant={outlet.has_alert ? 'destructive' : 'secondary'}>
                      {outlet.trend}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{outlet.current_watts}W / {outlet.max_watts}W</p>
                  <Progress value={Math.min(outlet.utilization, 100)} className="h-1.5 mt-2" />
                  <div className="mt-2 text-xs flex items-center justify-between">
                    <span>예측 임계</span>
                    <span className="font-semibold">
                      {outlet.predicted_breach_minutes === null ? '안정' : `${outlet.predicted_breach_minutes}분`}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Error Alert */}
      {error && (
        <Alert variant="destructive" className="border-red-500 bg-red-50 text-red-900 dark:bg-red-950/50 dark:text-red-200 shadow-sm">
          <AlertTitle className="font-bold flex items-center gap-2">🚨 오류</AlertTitle>
          <AlertDescription className="font-medium">{error}</AlertDescription>
        </Alert>
      )}

      {/* Power Alerts */}
      {alerts.length > 0 && (
        <div className="space-y-3">
          {alerts.map((alert, i) => (
            <Alert 
              key={`${alert.outlet_id}-${i}`} 
              variant={alert.level === 'critical' ? 'destructive' : 'default'}
              className={alert.level === 'critical' ? 'border-red-500 bg-red-50 text-red-900 dark:bg-red-950/50 dark:text-red-200 shadow-sm' : 'border-amber-500 bg-amber-50 text-amber-900 dark:bg-amber-950/50 dark:text-amber-200 shadow-sm'}
            >
              <AlertTitle className="font-bold flex items-center gap-2">
                {alert.level === 'critical' ? '🚨 심각한 과부하' : '⚠️ 전력 경고'}
              </AlertTitle>
              <AlertDescription className="font-medium">{alert.message}</AlertDescription>
            </Alert>
          ))}
        </div>
      )}

      {/* Outlet Cards */}
      {outlets.length === 0 ? (
        <Card>
          <CardContent className="py-8">
            <p className="text-center text-muted-foreground">등록된 콘센트가 없습니다.</p>
          </CardContent>
        </Card>
      ) : (
        outlets.map((outlet) => {
          const status = statuses[outlet.id]
          const util = status?.utilization ?? 0
          const currentW = status?.current_watts ?? 0
          const devices = status?.devices ?? []
          const rec = recommendations[outlet.id]
          const recLoading = loadingRec[outlet.id] ?? false

          return (
            <Card key={outlet.id} className={outletBorderClass(util)}>
              <CardHeader>
                <CardTitle className="flex justify-between items-center">
                  <span>{outlet.name}</span>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className="text-xs">{outlet.zone}구역</Badge>
                    <Badge variant={utilizationBadgeVariant(util)}>
                      {utilizationPercent(util)}
                    </Badge>
                  </div>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {/* Watts + Progress */}
                <div className="flex justify-between text-sm">
                  <span>{currentW}W / {outlet.max_watts}W</span>
                  <span className="font-mono">{utilizationPercent(util)}</span>
                </div>
                <Progress value={Math.min(util * 100, 100)} className="h-2" />

                {/* Overload warning inline */}
                {util >= 0.8 && (
                  <p className="text-sm font-medium text-red-600">
                    {util >= 1.0 ? '🔴 과부하 상태!' : '🟡 높은 사용량 - 주의 필요'}
                  </p>
                )}

                {/* Devices */}
                {devices.length > 0 && (
                  <div className="space-y-1">
                    <p className="text-xs text-muted-foreground font-medium">연결된 기기:</p>
                    <div className="flex flex-wrap gap-2">
                      {devices.map((d) => (
                        <div key={d.id} className="flex items-center gap-1">
                          <Badge variant="outline">{d.name} ({d.watts}W)</Badge>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-5 w-5 p-0 text-muted-foreground hover:text-destructive"
                            onClick={() => handleDeleteDevice(d.id)}
                          >
                            ✕
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Gemini Recommendation */}
                <div className="pt-2 border-t">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={recLoading}
                    onClick={() => handleGetRecommendation(outlet.id)}
                  >
                    {recLoading ? '분석 중...' : '🤖 AI 추천 받기'}
                  </Button>
                  {rec && (
                    <div className="mt-3 space-y-2 bg-muted/50 rounded-md p-3">
                      <p className="text-sm font-medium">💡 추천사항</p>
                      <ul className="text-sm space-y-1 list-disc list-inside">
                        {rec.recommendations.map((r) => (
                          <li key={`${outlet.id}-${r}`}>{r}</li>
                        ))}
                      </ul>
                      {rec.explanation && (
                        <p className="text-xs text-muted-foreground mt-2">{rec.explanation}</p>
                      )}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )
        })
      )}

      {/* Add Device Form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">➕ 기기 등록</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleAddDevice} className="flex flex-wrap gap-3 items-end">
            <div className="space-y-1">
              <label htmlFor="device-name" className="text-xs text-muted-foreground">기기명</label>
              <Input
                id="device-name"
                placeholder="MacBook Pro"
                value={deviceName}
                onChange={(e) => setDeviceName(e.target.value)}
                className="w-40"
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="device-type" className="text-xs text-muted-foreground">유형</label>
              <Select value={deviceType} onValueChange={setDeviceType}>
                <SelectTrigger id="device-type" className="w-32">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="laptop">노트북</SelectItem>
                  <SelectItem value="monitor">모니터</SelectItem>
                  <SelectItem value="charger">충전기</SelectItem>
                  <SelectItem value="desktop">데스크톱</SelectItem>
                  <SelectItem value="other">기타</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1">
              <label htmlFor="device-watts" className="text-xs text-muted-foreground">전력 (W)</label>
              <Input
                id="device-watts"
                type="number"
                placeholder="60"
                value={deviceWatts}
                onChange={(e) => setDeviceWatts(e.target.value)}
                className="w-24"
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="device-outlet" className="text-xs text-muted-foreground">콘센트</label>
              <Select value={deviceOutletId} onValueChange={setDeviceOutletId}>
                <SelectTrigger id="device-outlet" className="w-48">
                  <SelectValue placeholder="콘센트 선택" />
                </SelectTrigger>
                <SelectContent>
                  {outlets.map((o) => (
                    <SelectItem key={o.id} value={o.id}>
                      {o.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button type="submit" disabled={addingDevice || !deviceName || !deviceWatts || !deviceOutletId}>
              {addingDevice ? '등록 중...' : '등록'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
