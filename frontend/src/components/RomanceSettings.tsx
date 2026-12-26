"use client";

import { useEffect, useId, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { SettingsSection } from "@/components/app/SettingsSection";
import { useDirectory } from "@/components/conversations/ConversationDirectory";
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { Switch } from "@/components/ui/switch";
import { copy } from "@/i18n";
import { getRomanceMode, switchRomanceAdult, switchRomanceMode, type RomanceState } from "@/lib/api";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.settings.romance;

/**
 * 设置「恋爱模式」：选一位角色，一个开关；按角色分开算，默认关。
 * 打开后她的提示词多两段：你们是恋人，以及在合适的场合可以接受更暧昧的亲近
 * （聊天和主动搭话都算）。18 岁及以上的角色还能在恋爱模式开着时单独打开成人向互动。
 */
export function RomanceSettings() {
  const { characters: configured } = useDirectory();
  const characters = configured ?? [];
  const [characterId, setCharacterId] = useState("");
  const [romance, setRomance] = useState<RomanceState | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [saving, setSaving] = useState(false);
  const id = useId();

  useEffect(() => {
    getRomanceMode().then(setRomance, (e) => setFailure(toFailure(e)));
  }, []);

  useEffect(() => {
    if (!characterId && characters.length > 0) setCharacterId(characters[0].id);
  }, [characters, characterId]);

  if (characters.length === 0) return null;
  const current = characters.find((character) => character.id === characterId);
  const romanceOn = romance?.on.includes(characterId) ?? false;
  const adultOn = romance?.adult.includes(characterId) ?? false;
  const adultAllowed = romance?.adult_allowed.includes(characterId) ?? false;
  const adultDescription =
    romance === null
      ? t.loading
      : !adultAllowed
        ? t.adultMinor
        : !romanceOn
          ? t.adultNeedsRomance
          : t.adultHint;

  async function changeRomance(next: boolean) {
    setSaving(true);
    setFailure(null);
    try {
      await switchRomanceMode(characterId, next);
      setRomance(await getRomanceMode());
    } catch (e) {
      setFailure(toFailure(e));
    } finally {
      setSaving(false);
    }
  }

  async function changeAdult(next: boolean) {
    setSaving(true);
    setFailure(null);
    try {
      await switchRomanceAdult(characterId, next);
      setRomance(await getRomanceMode());
    } catch (e) {
      setFailure(toFailure(e));
    } finally {
      setSaving(false);
    }
  }

  return (
    <SettingsSection description={t.intro}>
      <FieldGroup>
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
        <Field orientation="horizontal">
          <FieldContent>
            <FieldLabel htmlFor={`${id}-on`}>{t.switchLabel(current?.name ?? "")}</FieldLabel>
            <FieldDescription>{t.hint}</FieldDescription>
          </FieldContent>
          {romance === null ? (
            <Spinner />
          ) : (
            <Switch
              id={`${id}-on`}
              checked={romanceOn}
              disabled={saving}
              onCheckedChange={(next) => void changeRomance(next)}
            />
          )}
        </Field>
        <Field orientation="horizontal">
          <FieldContent>
            <FieldLabel htmlFor={`${id}-adult`}>{t.adultLabel(current?.name ?? "")}</FieldLabel>
            <FieldDescription>{adultDescription}</FieldDescription>
          </FieldContent>
          {romance === null ? (
            <Spinner />
          ) : (
            <Switch
              id={`${id}-adult`}
              checked={adultOn}
              disabled={saving || !romanceOn || !adultAllowed}
              onCheckedChange={(next) => void changeAdult(next)}
            />
          )}
        </Field>
      </FieldGroup>
      {failure && <FailureNotice failure={failure} />}
    </SettingsSection>
  );
}
