import type { ReactNode } from "react";

import { AboutSettings } from "@/components/AboutSettings";
import { AdminEntry } from "@/components/AdminEntry";
import { AppearanceSettings } from "@/components/AppearanceSettings";
import { CallSettings } from "@/components/CallSettings";
import { DataPackageSettings } from "@/components/DataPackageSettings";
import { DailyLifeSettings } from "@/components/DailyLifeSettings";
import { RomanceSettings } from "@/components/RomanceSettings";
import { WorldlinesSettings } from "@/components/WorldlinesSettings";
import { DeleteAccount } from "@/components/DeleteAccount";
import { HerViewSettings } from "@/components/HerViewSettings";
import { MemoriesSettings } from "@/components/MemoriesSettings";
import { MomentsSettings } from "@/components/MomentsSettings";
import { OwnKeysSettings } from "@/components/OwnKeysSettings";
import { ProducerProfileSettings } from "@/components/ProducerProfileSettings";
import { ReachOutsSettings } from "@/components/ReachOutsSettings";
import { SettingsPane } from "@/components/settings/SettingsPane";
import { SignInSettings } from "@/components/SignInSettings";
import { SignOutSettings } from "@/components/SignOutSettings";
import { StatsSettings } from "@/components/StatsSettings";
import type { SettingsCategory } from "@/lib/settingsCategory";

/** 各类二级页面的内容，按 spec「设置：二级」。记忆和统计自己带页首末端的「清空」「分享」，整页由它们画。 */
const PANELS: Record<Exclude<SettingsCategory, "memories" | "stats">, ReactNode> = {
  profile: <ProducerProfileSettings />,
  "her-view": <HerViewSettings />,
  "daily-life": <DailyLifeSettings />,
  romance: <RomanceSettings />,
  worldlines: <WorldlinesSettings />,
  call: <CallSettings />,
  "reach-outs": <ReachOutsSettings />,
  moments: <MomentsSettings />,
  appearance: <AppearanceSettings />,
  "own-keys": <OwnKeysSettings />,
  "sign-in": (
    <>
      <SignInSettings />
      <AdminEntry />
      <SignOutSettings />
      <DeleteAccount />
    </>
  ),
  "data-package": <DataPackageSettings />,
  about: <AboutSettings />,
};

/** 设置一类的二级页面。 */
export function SettingsCategoryPage({ category }: { category: SettingsCategory }) {
  if (category === "memories") return <MemoriesSettings />;
  if (category === "stats") return <StatsSettings />;
  return <SettingsPane category={category}>{PANELS[category]}</SettingsPane>;
}
