// 后台的「判官自测」与最近失败（票 01）：测试一次问判官对一句固定的话怎么看，
// 不产生消息、不改好感、不记一次服务调用；最近失败说清哪一类、什么时间、原话。

import { api, json } from "@/lib/api";

export type JudgeTestResult = {
  text: string;
  character: string;
  level: number;
  out_of_line: boolean;
  manipulation: boolean;
  probabilities: { levels: Record<string, number>; out_of_line: number; manipulation: number };
  thresholds: { out_of_line: number; manipulation: number };
};

export type JudgeHealth = {
  last_ok_at: string | null;
  last_fail_at: string | null;
  kind: string | null;
  reason: string | null;
};

/** 最近一次判官的回答：何时答过、何时失败过、哪一类、原话。 */
export async function getJudgeHealth(): Promise<JudgeHealth> {
  return json(await api("/api/admin/judge/health"));
}

/** 用一句固定的话试跑当前的判官模型。 */
export async function testJudge(): Promise<JudgeTestResult> {
  return json(
    await api("/api/admin/judge/test", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({}),
    }),
  );
}
