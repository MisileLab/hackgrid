import { useEffect, useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

// --- Types ---
interface Participant {
  id: string
  name: string
  role: string
  skills: string[]
  interests: string[]
  looking_for: string[]
}

interface MatchResult {
  participant_id: string
  participant_name: string
  score: number
  explanation: string
}

export default function NetworkingPanel() {
  const [participants, setParticipants] = useState<Participant[]>([])
  const [selectedParticipantId, setSelectedParticipantId] = useState<string>('')
  const [matches, setMatches] = useState<MatchResult[]>([])
  
  const [loadingParticipants, setLoadingParticipants] = useState(true)
  const [loadingMatches, setLoadingMatches] = useState(false)
  const [registering, setRegistering] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form State
  const [name, setName] = useState('')
  const [role, setRole] = useState('')
  const [skills, setSkills] = useState('')
  const [interests, setInterests] = useState('')
  const [lookingFor, setLookingFor] = useState('')

  const fetchParticipants = useCallback(async () => {
    try {
      setLoadingParticipants(true)
      const res = await fetch('/api/participants/')
      if (!res.ok) throw new Error('참가자 목록을 불러오는데 실패했습니다.')
      const data = await res.json()
      setParticipants(data.participants || [])
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('알 수 없는 오류가 발생했습니다.')
      }
    } finally {
      setLoadingParticipants(false)
    }
  }, [])

  useEffect(() => {
    fetchParticipants()
  }, [fetchParticipants])

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name || !role) {
      setError('이름과 역할을 입력해주세요.')
      return
    }

    try {
      setRegistering(true)
      setError(null)
      
      const payload = {
        name,
        role,
        skills: skills.split(',').map(s => s.trim()).filter(Boolean),
        interests: interests.split(',').map(s => s.trim()).filter(Boolean),
        looking_for: lookingFor.split(',').map(s => s.trim()).filter(Boolean)
      }

      const res = await fetch('/api/participants/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })

      if (!res.ok) throw new Error('참가자 등록에 실패했습니다.')
      
      const newParticipant = await res.json()
      
      // Reset form
      setName('')
      setRole('')
      setSkills('')
      setInterests('')
      setLookingFor('')
      
      // Refresh list and select the new participant
      await fetchParticipants()
      setSelectedParticipantId(newParticipant.id)
      
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('알 수 없는 오류가 발생했습니다.')
      }
    } finally {
      setRegistering(false)
    }
  }

  const fetchMatches = useCallback(async (id: string) => {
    if (!id) return
    try {
      setLoadingMatches(true)
      setError(null)
      const res = await fetch(`/api/participants/${id}/matches`)
      if (!res.ok) {
        const errorData = await res.json().catch(() => null)
        throw new Error(errorData?.detail || '매칭 결과를 불러오는데 실패했습니다.')
      }
      const data = await res.json()
      setMatches(data.matches || [])
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('알 수 없는 오류가 발생했습니다.')
      }
      setMatches([])
    } finally {
      setLoadingMatches(false)
    }
  }, [])

  useEffect(() => {
    if (selectedParticipantId) {
      fetchMatches(selectedParticipantId)
    } else {
      setMatches([])
    }
  }, [selectedParticipantId, fetchMatches])

  return (
    <div className="space-y-6">
      {error && (
        <Alert variant="destructive" className="border-red-500 bg-red-50 text-red-900 dark:bg-red-950/50 dark:text-red-200 shadow-sm">
          <AlertTitle className="font-bold flex items-center gap-2">🚨 오류 발생</AlertTitle>
          <AlertDescription className="font-medium">{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left Column: Registration Form */}
        <div className="md:col-span-1 space-y-6">
          <Card className="border-blue-100 dark:border-blue-900/30 shadow-sm bg-white dark:bg-slate-900/50">
            <CardHeader>
              <CardTitle>프로필 등록</CardTitle>
              <CardDescription>새로운 참가자 프로필을 등록하세요.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleRegister} className="space-y-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">이름</label>
                  <Input 
                    placeholder="예: 홍길동" 
                    value={name} 
                    onChange={e => setName(e.target.value)} 
                    disabled={registering}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">역할</label>
                  <Select value={role} onValueChange={setRole} disabled={registering}>
                    <SelectTrigger>
                      <SelectValue placeholder="역할 선택" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="developer">개발자</SelectItem>
                      <SelectItem value="designer">디자이너</SelectItem>
                      <SelectItem value="pm">기획자</SelectItem>
                      <SelectItem value="hardware">하드웨어 엔지니어</SelectItem>
                      <SelectItem value="ai">AI 엔지니어</SelectItem>
                      <SelectItem value="other">기타</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">스킬 (쉼표로 구분)</label>
                  <Input 
                    placeholder="예: React, Python, Figma" 
                    value={skills} 
                    onChange={e => setSkills(e.target.value)} 
                    disabled={registering}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">관심사 (쉼표로 구분)</label>
                  <Input 
                    placeholder="예: 클라우드, UX, IoT" 
                    value={interests} 
                    onChange={e => setInterests(e.target.value)} 
                    disabled={registering}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">찾는 파트너 스킬 (쉼표로 구분)</label>
                  <Input 
                    placeholder="예: 백엔드, UI/UX" 
                    value={lookingFor} 
                    onChange={e => setLookingFor(e.target.value)} 
                    disabled={registering}
                  />
                </div>
                <Button type="submit" className="w-full bg-blue-600 hover:bg-blue-700 text-white dark:bg-blue-600 dark:hover:bg-blue-700" disabled={registering}>
                  {registering ? '등록 중...' : '등록하기'}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Matching Results */}
        <div className="md:col-span-2 space-y-6">
          <Card className="border-blue-100 dark:border-blue-900/30 shadow-sm bg-white dark:bg-slate-900/50">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <div>
                <CardTitle>나의 매칭</CardTitle>
                <CardDescription>프로필을 선택하여 추천 팀원을 확인하세요.</CardDescription>
              </div>
              <div className="w-64">
                <Select 
                  value={selectedParticipantId} 
                  onValueChange={setSelectedParticipantId}
                  disabled={loadingParticipants}
                >
                  <SelectTrigger>
                    <SelectValue placeholder={loadingParticipants ? "불러오는 중..." : "참가자 선택"} />
                  </SelectTrigger>
                  <SelectContent>
                    {participants.map(p => (
                      <SelectItem key={p.id} value={p.id}>{p.name} ({p.role})</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent>
              {!selectedParticipantId ? (
                <div className="text-center py-12 text-muted-foreground bg-muted/20 rounded-lg border border-dashed">
                  위에서 본인의 프로필을 선택하면 매칭된 팀원을 볼 수 있습니다.
                </div>
              ) : loadingMatches ? (
                <div className="text-center py-16 text-muted-foreground flex flex-col items-center justify-center space-y-4">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
                  <p className="font-medium text-blue-600/80 dark:text-blue-400/80">AI가 최적의 팀원을 분석하고 있습니다...</p>
                </div>
              ) : matches.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground bg-muted/20 rounded-lg border border-dashed">
                  아직 추천할 매칭 대상이 없습니다. 다른 참가자가 더 등록되길 기다려주세요.
                </div>
              ) : (
                <div className="grid gap-4">
                  {matches.map((match, index) => {
                    const matchedParticipant = participants.find(p => p.id === match.participant_id)
                    
                    return (
                      <Card key={match.participant_id} className={`border-l-4 shadow-sm hover:shadow-md transition-all ${index === 0 ? 'border-l-blue-500 bg-blue-50/20 dark:bg-blue-900/10' : 'border-l-blue-200 dark:border-l-blue-800'}`}>
                        <CardHeader className="pb-3">
                          <div className="flex justify-between items-start">
                            <div>
                              <CardTitle className="text-lg flex items-center gap-2 text-blue-950 dark:text-blue-50">
                                {match.participant_name}
                                {index === 0 && <Badge className="bg-blue-500/10 text-blue-700 hover:bg-blue-500/20 border-none dark:text-blue-300">Best Match</Badge>}
                              </CardTitle>
                              <p className="text-sm text-muted-foreground mt-1">
                                {matchedParticipant?.role || '알 수 없음'}
                              </p>
                            </div>
                            <div className="flex flex-col items-end">
                              <span className="text-2xl font-bold text-blue-600 dark:text-blue-400">{match.score}</span>
                              <span className="text-xs text-muted-foreground">점</span>
                            </div>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="bg-muted/30 p-3 rounded-md text-sm border border-muted">
                            <p className="leading-relaxed">"{match.explanation}"</p>
                          </div>
                          
                          {matchedParticipant && (
                            <div className="flex flex-wrap gap-2">
                              {matchedParticipant.skills.map((skill, i) => (
                                <Badge key={i} variant="secondary" className="text-xs">{skill}</Badge>
                              ))}
                            </div>
                          )}
                          
                          <Button size="sm" className="w-full mt-2 group" variant="outline">
                            이 사람과 대화해보세요
                            <span className="ml-2 group-hover:translate-x-1 transition-transform">→</span>
                          </Button>
                        </CardContent>
                      </Card>
                    )
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
