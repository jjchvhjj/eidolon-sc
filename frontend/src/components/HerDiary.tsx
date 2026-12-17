"use client";

import { useEffect, useId, useRef, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { SettingsSection } from "@/components/app/SettingsSection";
import { useDirectory } from "@/components/conversations/ConversationDirectory";
import { Button } from "@/components/ui/button";
import { Empty, EmptyHeader, EmptyTitle } from "@/components/ui/empty";
import { Field, FieldLabel } from "@/components/ui/field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { copy } from "@/i18n";
import { getDiaries, type Diaries } from "@/lib/api";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.settings.dailyLife.diary;

/**
 * 设置「过日子」里的「她的日记」：选一位角色，看她最近的日记（今天的没有时会现写一篇）。
 * `diary` 开关关着时只写一句说明。
 */
export function HerDiary() {
  const { account, characters: configured } = useDirectory();
  const characters = configured ?? [];
  const [characterId, setCharacterId] = useState("");
  const [diaries, setDiaries] = useState<Diaries | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [loading, setLoading] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const latest = useRef(0);
  const id = useId();
  const enabled = account?.daily_life.diary ?? false;

  useEffect(() => {
    if (!characterId && characters.length > 0) setCharacterId(characters[0].id);
  }, [characters, characterId]);

  useEffect(() => {
    if (!characterId || !enabled) return;
    const request = ++latest.current;
    setLoading(true);
    setFailure(null);
    setDiaries(null);
    getDiaries(characterId)
      .then(
        (next) => request === latest.current && setDiaries(next),
        (e) => request === latest.current && setFailure(toFailure(e)),
      )
      .finally(() => request === latest.current && setLoading(false));
  }, [characterId, enabled, attempt]);

  if (!account) return null;
  if (!enabled) return <SettingsSection title={t.title} description={t.off} />;

  return (
    <SettingsSection title={t.title}>
      <Field>
        <FieldLabel htmlFor={`${id}-character`}>{t.characterLabel}</FieldLabel>
        <Select value={characterId} onValueChange={(value) => value && setCharacterId(value)}>
          <SelectTrigger id={`${id}-character`} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {characters.map((character) => (
              <SelectItem key={character.id} value={character.id}>
                {character.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      {failure ? (
        <div className="flex flex-col items-start gap-3">
          <FailureNotice failure={failure} />
          <Button size="sm" variant="outline" onClick={() => setAttempt((n) => n + 1)}>
            {t.retry}
          </Button>
        </div>
      ) : loading ? (
        <p className="flex items-center gap-2 text-body text-muted-foreground">
          <Spinner />
          {t.loading}
        </p>
      ) : diaries && diaries.entries.length > 0 ? (
        <ul className="flex flex-col gap-4">
          {diaries.entries.map((entry) => (
            <li key={entry.day} className="flex flex-col gap-1">
              <span className="text-meta text-muted-foreground">{entry.day}</span>
              <p className="text-body whitespace-pre-line">{entry.text}</p>
            </li>
          ))}
        </ul>
      ) : (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>{t.empty}</EmptyTitle>
          </EmptyHeader>
        </Empty>
      )}
    </SettingsSection>
  );
}
