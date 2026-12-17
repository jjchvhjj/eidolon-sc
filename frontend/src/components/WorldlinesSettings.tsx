"use client";

import { useEffect, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { SettingsSection } from "@/components/app/SettingsSection";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { copy } from "@/i18n";
import {
  archiveWorldline,
  createWorldline,
  getWorldlines,
  renameWorldline,
  switchWorldline,
  type Worldline,
} from "@/lib/api";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.settings.worldlines;

/**
 * 设置「世界线」：列出未归档的线（当前那条打「当前」），能切到别的、改名、归档，也能新建一条。
 * 一条线一个存档：切换后聊天跟着线走，互不可见。
 */
export function WorldlinesSettings() {
  const [lines, setLines] = useState<Worldline[] | null>(null);
  const [fresh, setFresh] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);

  async function load() {
    setLines(await getWorldlines());
  }

  useEffect(() => {
    load().catch((e) => setFailure(toFailure(e)));
  }, []);

  async function act(work: () => Promise<unknown>) {
    setBusy(true);
    setFailure(null);
    try {
      await work();
      await load();
      window.location.reload();
    } catch (e) {
      setFailure(toFailure(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <SettingsSection description={t.intro}>
      {failure && <FailureNotice failure={failure} />}
      {lines === null ? (
        <p className="flex items-center gap-2 text-body text-muted-foreground">
          <Spinner />
          {t.loading}
        </p>
      ) : (
        <ul className="flex flex-col">
          {lines.map((line) => (
            <li key={line.id} className="flex flex-wrap items-center gap-2 border-b py-2">
              {editing === line.id ? (
                <>
                  <Input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    aria-label={t.nameLabel}
                    className="flex-1"
                  />
                  <Button
                    size="sm"
                    disabled={busy || !name.trim()}
                    onClick={() =>
                      void act(async () => {
                        await renameWorldline(line.id, name);
                        setEditing(null);
                      })
                    }
                  >
                    {t.save}
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setEditing(null)}>
                    {copy.common.cancel}
                  </Button>
                </>
              ) : (
                <>
                  <span className="flex-1 font-medium">{line.name}</span>
                  {line.is_current ? (
                    <span className="text-meta text-muted-foreground">{t.current}</span>
                  ) : (
                    <>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busy}
                        onClick={() => void act(() => switchWorldline(line.id))}
                      >
                        {t.switchTo}
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        disabled={busy}
                        onClick={() => {
                          setEditing(line.id);
                          setName(line.name);
                        }}
                      >
                        {t.rename}
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        disabled={busy}
                        onClick={() => void act(() => archiveWorldline(line.id))}
                      >
                        {t.archive}
                      </Button>
                    </>
                  )}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <Input
          value={fresh}
          onChange={(e) => setFresh(e.target.value)}
          placeholder={t.newPlaceholder}
          aria-label={t.newLabel}
          className="flex-1"
        />
        <Button
          size="sm"
          disabled={busy || !fresh.trim()}
          onClick={() =>
            void act(async () => {
              await createWorldline(fresh);
              setFresh("");
            })
          }
        >
          {t.create}
        </Button>
      </div>
    </SettingsSection>
  );
}
