<script setup lang="ts">
import { computed } from 'vue'
import type { Pet } from '@/types'
import { getGroupColor } from '@/utils/constants/groupColors'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'

interface Props {
  pet: Pet
  index: number
  mode?: 'rich' | 'compact'
}

const props = withDefaults(defineProps<Props>(), { mode: 'rich' })
const emit = defineEmits<{ click: [pet: Pet] }>()

const statTotal = computed(() => {
  const stats = props.pet.stats || {}
  if (stats.total) return Number(stats.total)
  return ['hp', 'atk', 'matk', 'def', 'mdef', 'spd']
    .reduce((sum, key) => sum + Number((stats as Record<string, number | undefined>)[key] || 0), 0)
})

const groupColor = computed(() => getGroupColor(props.pet.group))
const attrs = computed(() => (props.pet.attributes || []).slice(0, 3))

const STAGE_META: Record<string, { cls: string; short: string }> = {
  'I阶段': { cls: 'stage-1', short: 'I' },
  'II阶段': { cls: 'stage-2', short: 'II' },
  'III阶段': { cls: 'stage-3', short: 'III' },
  '首领化': { cls: 'stage-leader', short: '首领' }
}
const stageMeta = computed(() => STAGE_META[props.pet.stage || 'I阶段'] || STAGE_META['I阶段'])
</script>

<template>
  <!-- 紧凑图鉴模式 -->
  <div
    v-if="mode === 'compact'"
    class="pet-card-compact"
    :style="{ animationDelay: (index % 24) * 18 + 'ms' }"
    @click="emit('click', pet)"
  >
    <div class="compact-thumb">
      <img :src="pet.image_url || pet.portrait_url" :alt="pet.name" loading="lazy" decoding="async" />
      <span class="compact-dot" :style="{ background: groupColor }"></span>
      <span class="compact-stage" :class="stageMeta.cls">{{ stageMeta.short }}</span>
      <div class="compact-attrs">
        <img v-for="attr in attrs" :key="attr" :src="getAttributeIconPath(attr)" :alt="attr" :title="attr + '系'" />
      </div>
    </div>
    <span class="compact-name">{{ pet.name }}</span>
    <span class="compact-stat">{{ statTotal || '—' }}</span>
  </div>

  <!-- 大卡片模式 -->
  <div
    v-else
    class="pet-card"
    :style="{ animationDelay: (index % 12) * 45 + 'ms' }"
    @click="emit('click', pet)"
  >
    <div class="card-badge" :style="{ background: groupColor }">{{ pet.group }}</div>
    <span class="stage-badge" :class="stageMeta.cls">{{ pet.stage || 'I阶段' }}</span>

    <div class="card-image-wrapper">
      <img
        :src="pet.portrait_url || pet.image_url"
        :alt="pet.name"
        class="pet-image"
        loading="lazy"
        decoding="async"
      />
      <div class="image-shine"></div>
    </div>

    <div class="card-content">
      <h3 class="pet-name">{{ pet.name }}</h3>

      <div class="pet-attributes">
        <span v-for="attr in attrs" :key="attr" class="attr-chip">
          <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-icon" />
          <span class="attr-name">{{ attr }}</span>
        </span>
      </div>

      <div class="card-foot">
        <div class="stat-pill">
          <span class="stat-label">种族值</span>
          <span class="stat-value">{{ statTotal || '—' }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ═══════════ 大卡片 ═══════════ */
.pet-card {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: 12px 12px 14px;
  border-radius: 20px;
  background: #ffffff;
  border: 1px solid rgba(148, 163, 184, 0.18);
  box-shadow: 0 10px 26px -14px rgba(15, 23, 42, 0.35), 0 1px 2px rgba(15, 23, 42, 0.04);
  cursor: pointer;
  overflow: hidden;
  opacity: 0;
  transform: translateY(18px);
  animation: cardEntry 0.5s cubic-bezier(0.22, 0.8, 0.3, 1) forwards;
  transition: transform 0.28s cubic-bezier(0.22, 0.8, 0.3, 1), box-shadow 0.28s ease, border-color 0.28s ease;
}

@keyframes cardEntry {
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.pet-card:hover {
  transform: translateY(-6px);
  border-color: rgba(96, 165, 250, 0.55);
  box-shadow: 0 20px 40px -16px rgba(37, 99, 235, 0.45), 0 1px 2px rgba(15, 23, 42, 0.05);
}

.pet-card:active {
  transform: translateY(-3px) scale(0.995);
}

.card-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 3;
  padding: 4px 10px;
  border-radius: 999px;
  color: #ffffff;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.4px;
  box-shadow: 0 4px 12px -4px rgba(15, 23, 42, 0.45);
  max-width: calc(100% - 20px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-image-wrapper {
  position: relative;
  aspect-ratio: 1;
  border-radius: 14px;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 18%, rgba(255, 255, 255, 0.95) 0%, rgba(255, 255, 255, 0) 62%),
    linear-gradient(160deg, #eef4ff 0%, #e4eefc 55%, #e9f5ff 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

.card-image-wrapper::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  box-shadow: inset 0 0 0 1px rgba(148, 163, 184, 0.16);
  pointer-events: none;
}

.pet-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
  position: relative;
  z-index: 1;
  padding: 4px;
  filter: drop-shadow(0 8px 14px rgba(15, 23, 42, 0.16));
  transition: transform 0.32s cubic-bezier(0.22, 0.8, 0.3, 1), filter 0.32s ease;
}

.pet-card:hover .pet-image {
  transform: scale(1.08) translateY(-2px);
  filter: drop-shadow(0 14px 22px rgba(15, 23, 42, 0.22));
}

.image-shine {
  position: absolute;
  top: 0;
  left: -120%;
  width: 60%;
  height: 100%;
  background: linear-gradient(100deg, transparent, rgba(255, 255, 255, 0.65), transparent);
  transform: skewX(-12deg);
  transition: left 0.65s ease;
  z-index: 2;
}

.pet-card:hover .image-shine {
  left: 130%;
}

.card-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.pet-name {
  margin: 0;
  font-size: 16px;
  font-weight: 800;
  color: #1e293b;
  letter-spacing: 0.4px;
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pet-attributes {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 5px;
}

.attr-chip {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 22px;
  padding: 0 7px 0 3px;
  border-radius: 999px;
  background: #f4f7fc;
  border: 1px solid rgba(148, 163, 184, 0.18);
}

.attr-icon {
  width: 16px;
  height: 16px;
  object-fit: contain;
}

.attr-name {
  font-size: 10.5px;
  font-weight: 700;
  color: #64748b;
}

.card-foot {
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding-top: 2px;
}

.stat-pill {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  background: linear-gradient(135deg, rgba(79, 157, 255, 0.12), rgba(37, 99, 235, 0.12));
  border: 1px solid rgba(59, 130, 246, 0.28);
  transition: background 0.28s ease, border-color 0.28s ease;
}

.pet-card:hover .stat-pill {
  background: linear-gradient(135deg, #4f9dff, #2563eb);
  border-color: transparent;
}

.stat-label {
  font-size: 10.5px;
  font-weight: 700;
  color: #64748b;
  transition: color 0.28s ease;
}

.stat-value {
  font-size: 14px;
  font-weight: 900;
  color: #2563eb;
  letter-spacing: 0.3px;
  transition: color 0.28s ease;
}

.pet-card:hover .stat-label,
.pet-card:hover .stat-value {
  color: #ffffff;
}

.stage-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 800;
  letter-spacing: 0.3px;
  border: 1px solid transparent;
  box-shadow: 0 4px 10px -5px rgba(15, 23, 42, 0.45);
  white-space: nowrap;
  max-width: calc(100% - 20px);
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 阶段配色 */
.stage-1 {
  background: rgba(241, 245, 249, 0.96);
  color: #475569;
  border-color: rgba(148, 163, 184, 0.55);
}

.stage-2 {
  background: linear-gradient(135deg, #38bdf8, #0284c7);
  color: #ffffff;
  border-color: transparent;
}

.stage-3 {
  background: linear-gradient(135deg, #a78bfa, #7c3aed);
  color: #ffffff;
  border-color: transparent;
}

.stage-leader {
  background: linear-gradient(135deg, #fbbf24, #f59e0b);
  color: #ffffff;
  border-color: transparent;
  box-shadow: 0 4px 12px -5px rgba(245, 158, 11, 0.9);
}

/* ═══════════ 紧凑图鉴卡片 ═══════════ */
.pet-card-compact {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 7px 6px 8px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(148, 163, 184, 0.18);
  cursor: pointer;
  overflow: hidden;
  opacity: 0;
  transform: translateY(8px);
  animation: compactEntry 0.32s ease forwards;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease, transform 0.2s ease;
}

@keyframes compactEntry {
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.pet-card-compact:hover {
  background: #ffffff;
  border-color: rgba(96, 165, 250, 0.6);
  box-shadow: 0 8px 18px -8px rgba(37, 99, 235, 0.4);
  transform: translateY(-2px);
}

.compact-thumb {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  border-radius: 9px;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 15%, rgba(255, 255, 255, 0.95), rgba(255, 255, 255, 0) 65%),
    linear-gradient(160deg, #eef4ff, #e6f0fd);
  display: flex;
  align-items: center;
  justify-content: center;
}

.compact-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 2px;
  transition: transform 0.28s ease;
}

.pet-card-compact:hover .compact-thumb img {
  transform: scale(1.08);
}

.compact-dot {
  position: absolute;
  top: 4px;
  left: 4px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  box-shadow: 0 0 0 1.5px rgba(255, 255, 255, 0.9);
}

.compact-attrs {
  position: absolute;
  right: 3px;
  bottom: 3px;
  display: flex;
  gap: 2px;
}

.compact-stage {
  position: absolute;
  top: 3px;
  right: 3px;
  padding: 0 4px;
  height: 14px;
  line-height: 14px;
  border-radius: 4px;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.2px;
  border: 1px solid transparent;
}

.compact-attrs img {
  width: 13px;
  height: 13px;
  object-fit: contain;
  filter: drop-shadow(0 1px 2px rgba(15, 23, 42, 0.25));
}

.compact-name {
  max-width: 100%;
  font-size: 12px;
  font-weight: 800;
  color: #334155;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.3;
}

.compact-stat {
  font-size: 10px;
  font-weight: 800;
  color: #3b82f6;
  background: rgba(59, 130, 246, 0.1);
  border-radius: 5px;
  padding: 0 5px;
  line-height: 15px;
}
</style>
