/**
 * 사용 기록(익명). 날짜별 횟수만 쌓는다. 소원 내용 등 개인을 알아볼 정보는 받지 않는다.
 * 기기마다 앱이 만든 무작위 번호(did)는 "하루에 몇 대가 썼는지", "다시 왔는지" 세는 데만 쓴다.
 * 칸 이름(mode, game, k)은 리포트 사이트 공통 형식(오늘도 당구)에 맞춘다.
 */
export const EVENTS = [
  'open', // 앱을 켬 (mode: 처음 켠 뒤 지난 기간 d0/d1/d2-6/w1-3/m1+, k: home/onboard)
  'wish_set', // 소원을 적음 (k: first/again)
  'paper_grant', // 오늘의 색종이 받음 (k: 받은 뒤 남은 장수 구간 5/6-10/11-20/21+)
  'game_start', // 접기 시작 (mode: guided/fast, k: 몇 번째 학 구간)
  'game_end', // 학 완성 (mode: guided/fast, k: 걸린 시간 구간)
  'fold_quit', // 접다가 그만둠 (mode, k: 끝낸 단계 수 0~10)
  'fold_help', // 빠른 접기에서 ? 안내 켬
  'spin', // 완성한 학을 돌려 봄
  'jar_put', // 통에 넣음 (k: 마일스톤 수, 아니면 빈칸)
  'session', // 한 번 켜서 접은 학 수 (k: 0~9, 10 이상은 10) — 화면을 벗어날 때
  'stock', // 켰을 때 남은 색종이 (k: 0/1-5/6-10/11-20/21+)
  'reward_offer', // 보상형 버튼이 보임 (하루 한 번만 셈)
  'reward_click', // 보상형 버튼을 누름 (mode: paper=색종이 +5 / streak=연속 이어가기)
  'reward_notready', // 광고를 불러오지 못함
  'reward_done', // 끝까지 보고 색종이 받음
  'reward_skip', // 중간에 닫음
  'archive_open', // 소원 보관함 열기
  'streak_gift', // 연속 출석 선물 받음 (mode: pattern/foil, k: 연속 일수)
  'streak_reset', // 연속 기록이 끊겨 1일부터 (k: 끊긴 기록 구간)
  'streak_offer', // 광고로 이어가기 카드가 보임 (k: 연속 일수)
  'streak_saved', // 광고 보고 이어감 (k: 연속 일수)
  'streak_skip', // 이어가기 '괜찮아요' (k: 연속 일수)
  'calendar_open', // 출석 도장 달력 열기 (k: 연속 구간)
  'tilt', // 통 기울이기를 씀 — 실행당 한 번 (k: device/drag)
  'wish_done', // 천 마리 완성
  'st_att', // (iOS) 추적 허용 상태 (k: authorized/denied/restricted/notDetermined) — 하루 한 번
  'st_notif', // 알림 허용 상태 (k: on/off/unset) — 하루 한 번
  'st_widget', // 홈 위젯 개수 (k: 0/1/2/3+) — 하루 한 번
  'st_theme', // 다크 모드 (k: dark/light) — 하루 한 번
] as const;
export type EventName = (typeof EVENTS)[number];
const EVENT_SET = new Set<string>(EVENTS);
export const MAX_EVENTS = 60;

export interface IngestEvent {
  e: EventName;
  mode: string;
  game: string;
  k: string;
}
export interface IngestBatch {
  did: string;
  plat: string;
  ver: string;
  events: IngestEvent[];
}

const dim = (v: unknown, max = 16): string => (typeof v === 'string' && /^[A-Za-z0-9._-]*$/.test(v) ? v.slice(0, max) : '');

/** 들어온 기록을 검사한다. 모르는 이름·이상한 값은 버린다. */
export function parseBatch(body: unknown): IngestBatch | null {
  if (!body || typeof body !== 'object') return null;
  const b = body as Record<string, unknown>;
  const did = dim(b.did, 40);
  const plat = ['ios', 'android', 'web'].includes(b.plat as string) ? (b.plat as string) : '';
  if (!did || !plat || !Array.isArray(b.ev)) return null;
  const events: IngestEvent[] = [];
  for (const raw of b.ev.slice(0, MAX_EVENTS)) {
    if (!raw || typeof raw !== 'object') continue;
    const r = raw as Record<string, unknown>;
    if (typeof r.e !== 'string' || !EVENT_SET.has(r.e)) continue;
    events.push({ e: r.e as EventName, mode: dim(r.mode), game: dim(r.game, 4), k: dim(r.k) });
  }
  return { did, plat, ver: dim(b.ver) || '?', events };
}

/** 한국 시간 날짜 (YYYY-MM-DD) */
export function kstDay(now: number): string {
  return new Date(now + 9 * 3600_000).toISOString().slice(0, 10);
}
