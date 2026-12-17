import { describe, expect, it } from "vitest";
import type { Character, Memory } from "@/lib/api";
import {
  canMakePrivate,
  filterMemories,
  privateMark,
  sourceCharacter,
  supersededMark,
} from "@/lib/memories";

const mano: Character = {
  id: "mano",
  name: "櫻木真乃",
  intro: "",
  avatar_url: "/api/characters/mano/avatar",
  scsp_avatar_url: null,
  color: "#ffbad6",
  background_url: null,
  stand: null,
  idol_id: 1,
  name_zh: null,
  name_kana: null,
  name_romaji: null,
  unit: null,
  unit_reading: null,
  unit_order: null,
  greeting: null,
  call_opener: null,
  call_poster_url: null,
  voxels_url: null,
};

const memory = (source: string, superseded = false): Memory => ({
  id: 1,
  text: "制作人喜欢喝咖啡",
  source_character_id: source,
  source_character_name: source === "mano" ? "櫻木真乃" : null,
  created_at: "2026-09-01T12:00:00Z",
  superseded,
  visible_to: null,
});

describe("sourceCharacter", () => {
  it("找到记忆的来源角色，界面才能用她的颜色和头像标出来", () => {
    expect(sourceCharacter(memory("mano"), [mano])).toBe(mano);
  });

  it("来源角色已经不在配置里时没有角色", () => {
    expect(sourceCharacter(memory("hiori"), [mano])).toBeNull();
  });

  it("角色列表还没取到时也没有角色", () => {
    expect(sourceCharacter(memory("mano"), [])).toBeNull();
  });
});

describe("supersededMark", () => {
  it("被取代的记忆标出「已被取代」", () => {
    expect(supersededMark(memory("mano", true))).toBe("已被取代");
  });

  it("有效的记忆不标", () => {
    expect(supersededMark(memory("mano"))).toBeNull();
  });
});

describe("privateMark", () => {
  it("只对来源角色可见的记忆标出「只对 X 可见」", () => {
    expect(privateMark({ ...memory("mano"), visible_to: "mano" }, [mano])).toBe("只对櫻木真乃可见");
  });

  it("共享记忆不标", () => {
    expect(privateMark(memory("mano"), [mano])).toBeNull();
  });
});

describe("canMakePrivate", () => {
  it("来源角色还在配置里时能改成私密", () => {
    expect(canMakePrivate(memory("mano"))).toBe(true);
  });

  it("来源角色已不在时不能改成私密", () => {
    expect(canMakePrivate(memory("hiori"))).toBe(false);
  });
});

describe("filterMemories", () => {
  const coffee = memory("mano");
  const cat: Memory = {
    ...memory("hiori"),
    id: 2,
    text: "制作人养了一只叫小白的猫",
    source_character_name: null,
  };

  it("空搜索词返回全部记忆", () => {
    expect(filterMemories([coffee, cat], "", [mano])).toEqual([coffee, cat]);
    expect(filterMemories([coffee, cat], "   ", [mano])).toEqual([coffee, cat]);
  });

  it("按记忆内容筛选，不区分大小写", () => {
    expect(filterMemories([coffee, cat], "咖啡", [mano])).toEqual([coffee]);
    expect(filterMemories([{ ...coffee, text: "Producer likes Coffee" }], "COFFEE", [mano])).toHaveLength(1);
  });

  it("按来源角色的名字筛选", () => {
    expect(filterMemories([coffee, cat], "真乃", [mano])).toEqual([coffee]);
    expect(filterMemories([coffee, cat], "已不在", [mano])).toEqual([cat]);
  });

  it("没有匹配时返回空列表", () => {
    expect(filterMemories([coffee, cat], "不存在的词", [mano])).toEqual([]);
  });
});
