// 记忆页：每条记忆都标注来源角色（GLOSSARY.md「来源角色」），被取代的记忆标出「已被取代」（ADR-0014）。

import { copy } from "@/i18n";
import type { Character, Memory } from "@/lib/api";

/** 这条记忆的来源角色；她已经不在配置里（或角色列表还没取到）时为 null。 */
export function sourceCharacter(memory: Memory, characters: readonly Character[]): Character | null {
  return characters.find((c) => c.id === memory.source_character_id) ?? null;
}

/** 被取代的记忆旁边的标记；有效的记忆没有标记。 */
export function supersededMark(memory: Memory): string | null {
  return memory.superseded ? copy.memories.superseded : null;
}

/** 只对来源角色可见的记忆旁边的标记；共享记忆没有标记。 */
export function privateMark(memory: Memory, characters: readonly Character[]): string | null {
  if (memory.visible_to === null) return null;
  const source = sourceCharacter(memory, characters);
  const name = memory.source_character_name ?? source?.name ?? copy.memories.goneCharacter;
  return copy.memories.privateTo(name);
}

/** 这条记忆能不能改成私密：来源角色还在配置里才可。 */
export function canMakePrivate(memory: Memory): boolean {
  return memory.source_character_name !== null;
}

/** 按搜索词筛记忆：匹配记忆内容，也匹配来源角色的名字；空白搜索词不筛。 */
export function filterMemories(
  memories: readonly Memory[],
  query: string,
  characters: readonly Character[],
): Memory[] {
  const q = query.trim().toLowerCase();
  if (!q) return [...memories];
  return memories.filter((memory) => {
    const source = sourceCharacter(memory, characters);
    const name = memory.source_character_name ?? source?.name ?? copy.memories.goneCharacter;
    return memory.text.toLowerCase().includes(q) || name.toLowerCase().includes(q);
  });
}
