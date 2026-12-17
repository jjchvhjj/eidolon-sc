"use client";

import { useId, useState } from "react";

import { FailureNotice } from "@/components/app/FailureNotice";
import { SettingsSection } from "@/components/app/SettingsSection";
import { useDirectory } from "@/components/conversations/ConversationDirectory";
import { HerDiary } from "@/components/HerDiary";
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Switch } from "@/components/ui/switch";
import { copy } from "@/i18n";
import { switchDailyLife, type DailyLifeFeature } from "@/lib/api";
import { toFailure, type Failure } from "@/lib/failure";

const t = copy.settings.dailyLife;

const FEATURES: readonly DailyLifeFeature[] = ["weather", "anniversary", "diary", "plan"];

/**
 * 设置「过日子」：天气、纪念日、日记、每日行程四个开关，各自独立，默认全开。
 * 存在服务器上，一拨马上存，别的设备也生效；存不上就拨回去，照原话说明。
 */
export function DailyLifeSettings() {
  const { account, accountChanged } = useDirectory();
  const id = useId();
  const [saving, setSaving] = useState<DailyLifeFeature | null>(null);
  const [failure, setFailure] = useState<Failure | null>(null);

  if (!account) return null;
  const states = account.daily_life;

  function change(feature: DailyLifeFeature, next: boolean) {
    if (!account) return;
    setFailure(null);
    setSaving(feature);
    accountChanged((current) => ({
      ...current,
      daily_life: { ...current.daily_life, [feature]: next },
    }));
    switchDailyLife(feature, next).then(
      () => setSaving(null),
      (e) => {
        accountChanged((current) => ({
          ...current,
          daily_life: { ...current.daily_life, [feature]: !next },
        }));
        setFailure(toFailure(e));
        setSaving(null);
      },
    );
  }

  return (
    <>
      <SettingsSection>
        <FieldGroup>
          {FEATURES.map((feature) => (
            <Field key={feature} orientation="horizontal">
              <FieldContent>
                <FieldLabel htmlFor={`${id}-${feature}`}>{t.features[feature].label}</FieldLabel>
                <FieldDescription>{t.features[feature].description}</FieldDescription>
              </FieldContent>
              <Switch
                id={`${id}-${feature}`}
                checked={states[feature]}
                disabled={saving === feature}
                onCheckedChange={(on) => change(feature, on)}
              />
            </Field>
          ))}
          {failure && <FailureNotice failure={failure} />}
        </FieldGroup>
      </SettingsSection>
      <HerDiary />
    </>
  );
}
