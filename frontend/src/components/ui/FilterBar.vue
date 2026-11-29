<script setup lang="ts">
import type { FilterOptions } from '@/types'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'
import AppIcon from '@/components/ui/AppIcon.vue'

const STAT_ICON_RES = '/images/game_props'
const STAT_ASSET_RES = '/images/stat'

const ATTRIBUTES = ['普通', '草', '火', '水', '光', '地', '冰', '龙', '电', '毒', '虫', '武', '翼', '萌', '幽', '恶', '机械', '幻']
const CATEGORIES = ['普通精灵', '传说精灵', '战令精灵', '奇遇精灵', '活动精灵']
const STAGES = ['I阶段', 'II阶段', 'III阶段', '首领化']
const STAT_OPTIONS = [
  { value: 'total', label: '总和', icon: 'total' },
  { value: 'hp', label: '生命', icon: 'hp' },
  { value: 'atk', label: '物攻', icon: 'atk' },
  { value: 'matk', label: '魔攻', icon: 'matk' },
  { value: 'def', label: '物防', icon: 'def' },
  { value: 'mdef', label: '魔防', icon: 'mdef' },
  { value: 'spd', label: '速度', icon: 'spd' }
]

const statIconSrc = (key: string) => `${STAT_ASSET_RES}/${key}.png`

const STAGE_CLS: Record<string, string> = {
  'I阶段': 'stage-1',
  'II阶段': 'stage-2',
  'III阶段': 'stage-3',
  '首领化': 'stage-leader'
}
const stageClass = (stage: string) => STAGE_CLS[stage] || ''

interface Props {
  seasons: string[]
  filterOptions: FilterOptions
  viewMode?: 'rich' | 'compact'
}

const props = withDefaults(defineProps<Props>(), { viewMode: 'rich' })
const emit = defineEmits<{
  'update:filterOptions': [options: FilterOptions]
  'update:viewMode': [mode: 'rich' | 'compact']
}>()

const isUpdating = ref(false)
const searchTimeout = ref<number | null>(null)

const statOpen = ref(false)
const statSelectRef = ref<HTMLElement | null>(null)
const currentStatLabel = computed(
  () => STAT_OPTIONS.find(o => o.value === (props.filterOptions.statKey || 'total'))?.label || '总和'
)
const currentStatIcon = computed(
  () => STAT_OPTIONS.find(o => o.value === (props.filterOptions.statKey || 'total'))?.icon || 'total'
)

const hasActiveFilter = computed(
  () => Boolean(props.filterOptions.season || props.filterOptions.category || props.filterOptions.stage || props.filterOptions.attribute || props.filterOptions.search)
)

const lock = () => {
  isUpdating.value = true
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleAttributeChange = (attribute: string | null) => {
  lock()
  emit('update:filterOptions', { ...props.filterOptions, attribute })
}

const handleSeasonChange = (season: string | null) => {
  lock()
  emit('update:filterOptions', { ...props.filterOptions, season })
}

const handleCategoryChange = (category: string | null) => {
  lock()
  emit('update:filterOptions', { ...props.filterOptions, category })
}

const handleStageChange = (stage: string | null) => {
  lock()
  emit('update:filterOptions', { ...props.filterOptions, stage })
}

const handleSearchChange = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (searchTimeout.value) {
    clearTimeout(searchTimeout.value)
  }
  searchTimeout.value = window.setTimeout(() => {
    lock()
    emit('update:filterOptions', {
      ...props.filterOptions,
      search: target.value
    })
  }, 300)
}

const setSortDefault = () => {
  lock()
  emit('update:filterOptions', {
    ...props.filterOptions,
    sortBy: 'sort_order',
    sortOrder: 'asc'
  })
}

const setSort = (sortBy: string) => {
  lock()
  emit('update:filterOptions', {
    ...props.filterOptions,
    sortBy,
    sortOrder: sortBy === 'sort_order' ? 'asc' : 'desc'
  })
}

const selectStatKey = (statKey: string) => {
  statOpen.value = false
  emit('update:filterOptions', { ...props.filterOptions, statKey })
}

const resetAll = () => {
  lock()
  emit('update:filterOptions', {
    ...props.filterOptions,
    season: null,
    category: null,
    stage: null,
    attribute: null,
    search: ''
  })
}

const handleDocClick = (e: MouseEvent) => {
  if (statSelectRef.value && !statSelectRef.value.contains(e.target as Node)) {
    statOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', handleDocClick))
onBeforeUnmount(() => {
  document.removeEventListener('click', handleDocClick)
  if (searchTimeout.value) clearTimeout(searchTimeout.value)
})
</script>

<template>
  <div class="filter-bar" :class="{ 'is-updating': isUpdating }">
    <!-- 赛季 -->
    <div class="filter-row">
      <span class="filter-label">赛季</span>
      <div class="chip-group">
        <button class="chip" :class="{ active: !filterOptions.season }" @click="handleSeasonChange(null)">
          全部
        </button>
        <button
          v-for="season in seasons"
          :key="season"
          class="chip"
          :class="{ active: filterOptions.season === season }"
          @click="handleSeasonChange(season)"
        >
          {{ season }}
        </button>
      </div>
    </div>

    <!-- 类型 -->
    <div class="filter-row">
      <span class="filter-label">类型</span>
      <div class="chip-group">
        <button class="chip" :class="{ active: !filterOptions.category }" @click="handleCategoryChange(null)">
          全部
        </button>
        <button
          v-for="cat in CATEGORIES"
          :key="cat"
          class="chip"
          :class="{ active: filterOptions.category === cat }"
          @click="handleCategoryChange(cat)"
        >
          {{ cat }}
        </button>
      </div>
    </div>

    <!-- 阶段 -->
    <div class="filter-row">
      <span class="filter-label">阶段</span>
      <div class="chip-group">
        <button class="chip" :class="{ active: !filterOptions.stage }" @click="handleStageChange(null)">
          全部
        </button>
        <button
          v-for="stage in STAGES"
          :key="stage"
          class="chip chip--stage"
          :class="[filterOptions.stage === stage ? 'active' : '', stageClass(stage)]"
          @click="handleStageChange(stage)"
        >
          {{ stage }}
        </button>
      </div>
    </div>

    <!-- 属性 -->
    <div class="filter-row">
      <span class="filter-label">属性</span>
      <div class="attr-group">
        <button class="chip chip--sm" :class="{ active: !filterOptions.attribute }" @click="handleAttributeChange(null)">
          全部
        </button>
        <button
          v-for="attr in ATTRIBUTES"
          :key="attr"
          class="attr-button"
          :class="{ active: filterOptions.attribute === attr }"
          :title="attr + '系'"
          @click="handleAttributeChange(attr)"
        >
          <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-icon" />
        </button>
      </div>
    </div>

    <!-- 搜索 + 排序 -->
    <div class="filter-row filter-row--tail">
      <span class="filter-label">搜索</span>
      <div class="tail-content">
        <div class="search-box">
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3.5-3.5" stroke-linecap="round" />
          </svg>
          <input
            type="text"
            :value="filterOptions.search"
            @input="handleSearchChange"
            placeholder="输入精灵名称"
            class="search-input"
          />
        </div>

        <div class="sort-wrap">
          <span class="sort-title">排序</span>
          <button class="chip" :class="{ active: filterOptions.sortBy === 'sort_order' }" @click="setSortDefault">
            默认
          </button>

          <div class="sort-with-stat" :class="{ active: filterOptions.sortBy === 'stats' }">
            <button
              class="chip chip--inner"
              :class="{ active: filterOptions.sortBy === 'stats' }"
              @click="setSort('stats')"
            >
              <img :src="statIconSrc('total')" alt="" class="chip-icon chip-icon--race" />
              种族值
              <span class="arrow">↓</span>
            </button>

            <div ref="statSelectRef" class="stat-select">
              <button
                type="button"
                class="stat-trigger"
                :class="{ open: statOpen, active: filterOptions.sortBy === 'stats' }"
                @click="statOpen = !statOpen"
              >
                <span class="stat-badge" :class="`stat-badge--${currentStatIcon}`">
                  <img :src="statIconSrc(currentStatIcon)" alt="" class="stat-trigger-icon-img" />
                </span>
                <span class="stat-trigger-label">{{ currentStatLabel }}</span>
                <svg class="chevron" :class="{ open: statOpen }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4">
                  <path d="M6 9l6 6 6-6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>

              <transition name="drop">
                <div v-if="statOpen" class="stat-menu">
                  <div class="stat-menu-title">各项种族值</div>
                  <button
                    v-for="opt in STAT_OPTIONS"
                    :key="opt.value"
                    type="button"
                    class="stat-option"
                    :class="{ selected: (filterOptions.statKey || 'total') === opt.value }"
                    @click="selectStatKey(opt.value)"
                  >
                    <span class="stat-badge" :class="`stat-badge--${opt.value}`">
                      <img :src="statIconSrc(opt.icon)" alt="" class="stat-option-icon-img" />
                    </span>
                    <span class="stat-option-label">{{ opt.label }}</span>
                    <svg
                      v-if="(filterOptions.statKey || 'total') === opt.value"
                      class="check"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="3"
                    >
                      <path d="M5 13l4 4L19 7" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                  </button>
                </div>
              </transition>
            </div>
          </div>

          <button class="chip" :class="{ active: filterOptions.sortBy === 'star' }" @click="setSort('star')">
            <img :src="`${STAT_ICON_RES}/星光值.png`" alt="星光值" class="chip-icon" />
            星光值 <span class="arrow">↓</span>
          </button>
          <button class="chip" :class="{ active: filterOptions.sortBy === 'review' }" @click="setSort('review')">
            <img :src="`${STAT_ICON_RES}/洛克贝.png`" alt="洛克贝" class="chip-icon" />
            洛克贝 <span class="arrow">↓</span>
          </button>
        </div>

        <div class="view-switch" role="group" aria-label="展示方式">
          <button
            class="view-btn"
            :class="{ active: viewMode === 'rich' }"
            title="大卡片视图"
            @click="emit('update:viewMode', 'rich')"
          >
            <AppIcon name="grid" :size="13" /> 卡片
          </button>
          <button
            class="view-btn"
            :class="{ active: viewMode === 'compact' }"
            title="紧凑图鉴视图"
            @click="emit('update:viewMode', 'compact')"
          >
            <AppIcon name="clipboard" :size="13" /> 图鉴
          </button>
        </div>

        <transition name="drop">
          <button v-if="hasActiveFilter" class="reset-button" type="button" @click="resetAll">
            重置筛选
          </button>
        </transition>
      </div>
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  position: relative;
  background: #ffffff;
  border-radius: 20px;
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: 24px;
  border: 1px solid rgba(148, 163, 184, 0.18);
  box-shadow: 0 10px 28px -12px rgba(15, 23, 42, 0.18), 0 1px 2px rgba(15, 23, 42, 0.04);
  transition: opacity 0.2s ease;
}

.filter-bar.is-updating {
  opacity: 0.9;
}

.filter-row {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  align-items: center;
  gap: 10px;
  padding: 5px 0;
  min-height: 38px;
}

.filter-row + .filter-row {
  border-top: 1px dashed rgba(148, 163, 184, 0.16);
}

.filter-label {
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
  letter-spacing: 1px;
  white-space: nowrap;
  user-select: none;
}

.chip-group {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  align-items: center;
}

.chip {
  height: 30px;
  padding: 0 14px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
  border: 1px solid transparent;
  background: #f4f6fa;
  color: #5b6b82;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease, border-color 0.18s ease;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
  line-height: 1;
}

.chip:hover {
  background: #e8eefb;
  color: #2563eb;
}

.chip:active {
  transform: scale(0.97);
}

.chip.active {
  background: linear-gradient(135deg, #4f9dff 0%, #2563eb 100%);
  color: #ffffff;
  box-shadow: 0 4px 12px -3px rgba(37, 99, 235, 0.5);
}

.chip--sm {
  padding: 0 12px;
}

/* 阶段筛选：小圆点 + 分类配色 */
.chip--stage::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.75;
}

.chip--stage:not(.active).stage-1 {
  color: #64748b;
}

.chip--stage:not(.active).stage-2 {
  color: #0284c7;
}

.chip--stage:not(.active).stage-3 {
  color: #7c3aed;
}

.chip--stage:not(.active).stage-leader {
  color: #d97706;
}

.arrow {
  font-size: 11px;
  opacity: 0.85;
}

.chip-icon {
  width: 15px;
  height: 15px;
  object-fit: contain;
  flex-shrink: 0;
}

/* 属性 */
.attr-group {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  align-items: center;
}

.attr-button {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: #f8fafc;
  cursor: pointer;
  padding: 4px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease, background 0.18s ease;
}

.attr-button:hover {
  transform: translateY(-2px);
  border-color: #93c5fd;
  background: #ffffff;
  box-shadow: 0 4px 10px -2px rgba(37, 99, 235, 0.3);
}

.attr-button.active {
  border-color: #3b82f6;
  background: #ffffff;
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.22), 0 4px 12px -2px rgba(37, 99, 235, 0.45);
  transform: translateY(-1px);
}

.attr-icon {
  width: 22px;
  height: 22px;
  object-fit: contain;
  display: block;
}

/* 尾部：搜索 + 排序 */
.tail-content {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  min-width: 0;
}

.search-box {
  position: relative;
  flex: 1 1 220px;
  max-width: 280px;
  min-width: 160px;
}

.search-icon {
  position: absolute;
  left: 11px;
  top: 50%;
  transform: translateY(-50%);
  width: 15px;
  height: 15px;
  color: #a8b4c6;
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 32px;
  padding: 0 12px 0 32px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: #f8fafc;
  font-size: 13px;
  font-weight: 500;
  color: #1e293b;
  outline: none;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
}

.search-input::placeholder {
  color: #a8b4c6;
}

.search-input:focus {
  border-color: #93c5fd;
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.sort-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
}

.sort-title {
  font-size: 12px;
  font-weight: 600;
  color: #b6c2d2;
  padding-right: 2px;
  user-select: none;
}

/* 种族值 + 统计项选择 */
.sort-with-stat {
  display: inline-flex;
  align-items: center;
  border-radius: 10px;
  background: #f4f6fa;
  transition: background 0.18s ease;
}

.sort-with-stat.active {
  background: linear-gradient(135deg, rgba(79, 157, 255, 0.14), rgba(37, 99, 235, 0.14));
}

.chip--inner {
  background: transparent;
}

.chip--inner:hover {
  background: rgba(37, 99, 235, 0.08);
}

.chip--inner.active {
  background: linear-gradient(135deg, #4f9dff 0%, #2563eb 100%);
  box-shadow: 0 4px 12px -3px rgba(37, 99, 235, 0.5);
  border-radius: 10px 0 0 10px;
}

.stat-select {
  position: relative;
  display: inline-flex;
}

.stat-trigger {
  height: 30px;
  min-width: 86px;
  padding: 0 8px 0 10px;
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  border: none;
  border-left: 1px solid rgba(148, 163, 184, 0.28);
  border-radius: 0 10px 10px 0;
  background: transparent;
  color: #64748b;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.18s ease, background 0.18s ease;
}

.stat-trigger:hover {
  color: #2563eb;
  background: rgba(37, 99, 235, 0.08);
}

.stat-trigger.active {
  color: #2563eb;
  border-left-color: rgba(37, 99, 235, 0.28);
  font-weight: 700;
}

.stat-trigger.open {
  background: rgba(37, 99, 235, 0.12);
}

.stat-trigger-label {
  white-space: nowrap;
}

.stat-option-icon-img {
  width: 13px;
  height: 13px;
  object-fit: contain;
  display: block;
}

/* wiki 素材是白色图标，用彩色底衬托 */
.stat-badge {
  width: 18px;
  height: 18px;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.28);
}

.stat-trigger-icon-img {
  width: 11px;
  height: 11px;
  object-fit: contain;
  display: block;
}

.stat-badge--total {
  background: rgba(251, 191, 36, 0.16);
  box-shadow: inset 0 0 0 1px rgba(251, 191, 36, 0.4);
}

.stat-badge--total .stat-option-icon-img,
.stat-badge--total .stat-trigger-icon-img {
  width: 15px;
  height: 15px;
}

.stat-badge--hp {
  background: linear-gradient(135deg, #f87171, #ef4444);
}

.stat-badge--atk {
  background: linear-gradient(135deg, #fbbf24, #f97316);
}

.stat-badge--matk {
  background: linear-gradient(135deg, #a78bfa, #8b5cf6);
}

.stat-badge--def {
  background: linear-gradient(135deg, #60a5fa, #2563eb);
}

.stat-badge--mdef {
  background: linear-gradient(135deg, #22d3ee, #0891b2);
}

.stat-badge--spd {
  background: linear-gradient(135deg, #34d399, #10b981);
}

.chip-icon--race {
  width: 16px;
  height: 16px;
}

/* 展示方式切换 */
.view-switch {
  display: inline-flex;
  gap: 3px;
  padding: 3px;
  margin-left: auto;
  border-radius: 10px;
  background: #f1f5fa;
  border: 1px solid rgba(148, 163, 184, 0.22);
}

.view-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 26px;
  padding: 0 11px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #64748b;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, box-shadow 0.18s ease;
}

.view-btn:hover {
  background: rgba(37, 99, 235, 0.08);
  color: #2563eb;
}

.view-btn.active {
  background: linear-gradient(135deg, #4f9dff 0%, #2563eb 100%);
  color: #ffffff;
  box-shadow: 0 4px 12px -5px rgba(37, 99, 235, 0.7);
}

.stat-option-label {
  flex: 1;
}

.chevron {
  width: 13px;
  height: 13px;
  flex-shrink: 0;
  transition: transform 0.2s ease;
  opacity: 0.75;
}

.chevron.open {
  transform: rotate(180deg);
}

.stat-menu {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  z-index: 30;
  min-width: 148px;
  padding: 5px;
  border-radius: 12px;
  background: #ffffff;
  border: 1px solid rgba(148, 163, 184, 0.2);
  box-shadow: 0 12px 28px -8px rgba(15, 23, 42, 0.24);
}

.stat-menu-title {
  padding: 5px 8px 6px;
  font-size: 11px;
  font-weight: 700;
  color: #b6c2d2;
  letter-spacing: 0.5px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  margin-bottom: 4px;
  white-space: nowrap;
}

.stat-option {
  width: 100%;
  height: 30px;
  padding: 0 8px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #475569;
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  transition: background 0.15s ease, color 0.15s ease;
}

.stat-option:hover {
  background: #f1f5fb;
  color: #2563eb;
}

.stat-option.selected {
  color: #2563eb;
  background: rgba(59, 130, 246, 0.1);
}

.check {
  width: 13px;
  height: 13px;
  flex-shrink: 0;
}

.drop-enter-active,
.drop-leave-active {
  transition: opacity 0.16s ease, transform 0.16s ease;
  transform-origin: top right;
}

.drop-enter-from,
.drop-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.96);
}

/* 重置按钮 */
.reset-button {
  margin-left: auto;
  height: 28px;
  padding: 0 12px;
  border-radius: 9px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: #ffffff;
  color: #94a3b8;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.18s ease;
  white-space: nowrap;
}

.reset-button:hover {
  color: #ef4444;
  border-color: rgba(239, 68, 68, 0.4);
  background: rgba(239, 68, 68, 0.06);
}

/* ======== 移动端 ======== */
@media (max-width: 768px) {
  .filter-bar {
    padding: 12px 14px;
    border-radius: 16px;
    margin-bottom: 18px;
  }

  .filter-row {
    grid-template-columns: 1fr;
    gap: 6px;
    padding: 7px 0;
    min-height: 0;
  }

  .filter-label {
    font-size: 11px;
    letter-spacing: 0.5px;
  }

  .chip-group,
  .attr-group {
    gap: 5px;
  }

  .chip {
    height: 28px;
    padding: 0 11px;
    font-size: 12px;
  }

  .attr-button {
    width: 30px;
    height: 30px;
    padding: 3px;
  }

  .attr-icon {
    width: 20px;
    height: 20px;
  }

  .tail-content {
    gap: 8px;
  }

  .search-box {
    flex: 1 1 100%;
    max-width: none;
  }

  .sort-title {
    display: none;
  }

  .stat-trigger {
    min-width: 78px;
    font-size: 12px;
  }

  .view-switch {
    margin-left: 0;
    width: 100%;
    justify-content: center;
  }

  .view-btn {
    flex: 1 1 0;
    justify-content: center;
  }
}

@media (max-width: 480px) {
  .filter-bar {
    padding: 10px 12px;
    border-radius: 14px;
    margin-bottom: 14px;
  }

  .chip {
    height: 26px;
    padding: 0 9px;
    font-size: 11.5px;
  }

  .attr-button {
    width: 30px;
    height: 30px;
    padding: 2px;
  }

  .attr-icon {
    width: 21px;
    height: 21px;
  }

  .reset-button {
    height: 26px;
    font-size: 11px;
    margin-left: 0;
  }
}
</style>
