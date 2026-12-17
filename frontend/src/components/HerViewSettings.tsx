"use client";

import { useEffect, useId, useRef, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { useDirectory } from "@/components/conversations/ConversationDirectory";
import { SettingsPane } from "@/components/settings/SettingsPane";
import { Button } from "@/components/ui/button";
import { Empty, EmptyHeader, EmptyTitle } from "@/components/ui/empty";
import { Field, FieldLabel } from "@/components/ui/field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { copy } from "@/i18n";
import { getProducerView, type ProducerView } from "@/lib/api";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.settings.herView;

/**
 * 设置「她眼中的你」：选一位角色，看她从自己可见的记忆里写的小档案。
 * 有缓存直接出，没有就现生成（「正在生成…」）；没有可见记忆时是空状态；生成失败可以再试一次。
 */
export function HerViewSettings() {
  const characters = useDirectory().characters ?? [];
  const [characterId, setCharacterId] = useState("");
  const [view, setView] = useState<ProducerView | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [loading, setLoading] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const latest = useRef(0);
  const id = useId();

  // 角色目录载入后，默认选第一位。
  useEffect(() => {
    if (!characterId && characters.length > 0) setCharacterId(characters[0].id);
  }, [characters, characterId]);

  useEffect(() => {
    if (!characterId) return;
    const request = ++latest.current;
    setLoading(true);
    setFailure(null);
    setView(null);
    getProducerView(characterId)
      .then(
        (next) => request === latest.current && setView(next),
        (e) => request === latest.current && setFailure(toFailure(e)),
      )
      .finally(() => request === latest.current && setLoading(false));
  }, [characterId, attempt]);

  return (
    <SettingsPane category="her-view">
      <div className="flex flex-1 flex-col gap-4">
        <p className="text-body text-muted-foreground">{t.intro}</p>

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
            <Button size="sm" onClick={() => setAttempt((n) => n + 1)}>
              {t.retry}
            </Button>
          </div>
        ) : loading ? (
          <p className="flex items-center gap-2 text-body text-muted-foreground">
            <Spinner />
            {t.loading}
          </p>
        ) : view?.text ? (
          <p className="text-body whitespace-pre-line">{view.text}</p>
        ) : view ? (
          <Empty>
            <EmptyHeader>
              <EmptyTitle>{t.empty}</EmptyTitle>
            </EmptyHeader>
          </Empty>
        ) : null}
      </div>
    </SettingsPane>
  );
}
