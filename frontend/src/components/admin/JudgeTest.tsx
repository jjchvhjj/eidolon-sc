"use client";

import { useEffect, useId, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { Timestamp } from "@/components/app/admin/Timestamp";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { copy } from "@/i18n";
import { getJudgeHealth, testJudge, type JudgeHealth, type JudgeTestResult } from "@/lib/adminJudge";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.admin.judgeTest;

/**
 * 「判官」配置卡里下面那一块：一句说明、「测一下判官」（outline）和最近一次回答 / 失败的记录。
 * 点了就用固定的一句话问当前的判官模型，显示等级（0–4）、是否越界、是否操纵；不产生消息，也不改好感。
 * 失败时照原话显示原因，再读一遍记录（后端把最近失败记下来了）。
 */
export function JudgeTest() {
  const [health, setHealth] = useState<JudgeHealth | null>(null);
  const [result, setResult] = useState<JudgeTestResult | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [busy, setBusy] = useState(false);
  const titleId = useId();

  useEffect(() => {
    getJudgeHealth().then(setHealth, () => {});
  }, []);

  async function run() {
    setBusy(true);
    setFailure(null);
    try {
      setResult(await testJudge());
      setHealth(await getJudgeHealth());
    } catch (e) {
      setFailure(toFailure(e));
      getJudgeHealth().then(setHealth, () => {});
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby={titleId} className="flex flex-col gap-3 border-t pt-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <h3 id={titleId} className="font-medium">
            {t.title}
          </h3>
          <p className="text-muted-foreground">{t.hint}</p>
          {health && (
            <p className="text-muted-foreground">
              {health.last_ok_at ? (
                <>
                  {t.lastOk}
                  <Timestamp value={health.last_ok_at} />
                </>
              ) : (
                t.never
              )}
              {" · "}
              {health.last_fail_at ? (
                <>
                  {t.lastFail}
                  <Timestamp value={health.last_fail_at} />
                  {" · "}
                  {t.kinds[health.kind ?? "other"] ?? t.kinds.other}
                  {health.reason ? ` · ${health.reason}` : ""}
                </>
              ) : (
                t.noFailure
              )}
            </p>
          )}
        </div>
        <Button variant="outline" size="sm" disabled={busy} onClick={run}>
          {busy && <Spinner data-icon="inline-start" />}
          {busy ? t.busy : t.button}
        </Button>
      </div>
      {result && (
        <div className="flex flex-col gap-1">
          <p>{t.result(result.text)}</p>
          <p>
            {t.level(result.level, t.levels[result.level] ?? "")}
            {" · "}
            {t.outOfLine}
            {result.out_of_line ? t.yes : t.no}
            {" · "}
            {t.manipulation}
            {result.manipulation ? t.yes : t.no}
          </p>
        </div>
      )}
      {failure && <FailureNotice failure={failure} />}
    </section>
  );
}
