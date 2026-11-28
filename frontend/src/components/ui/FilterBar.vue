<script setup lang="ts">
import type { FilterOptions } from '@/types'
import { ref } from 'vue'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'

const ATTRIBUTES = ['普通', '草', '火', '水', '光', '地', '冰', '龙', '电', '毒', '虫', '武', '翼', '萌', '幽', '恶', '机械', '幻']
const CATEGORIES = ['普通精灵', '传说精灵', '战令精灵', '奇遇精灵', '活动精灵']

interface Props {
  groups: string[]
  seasons: string[]
  filterOptions: FilterOptions
}

const props = defineProps<Props>()
const emit = defineEmits<{
  'update:filterOptions': [options: FilterOptions]
}>()

const isUpdating = ref(false)
const searchTimeout = ref<number | null>(null)

const handleGroupChange = (group: string | null) => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    group
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleAttributeChange = (attribute: string | null) => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    attribute
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleSeasonChange = (season: string | null) => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    season
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleCategoryChange = (category: string | null) => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    category
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleSearchChange = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (searchTimeout.value) {
    clearTimeout(searchTimeout.value)
  }
  searchTimeout.value = window.setTimeout(() => {
    isUpdating.value = true
    emit('update:filterOptions', {
      ...props.filterOptions,
      search: target.value
    })
    setTimeout(() => { isUpdating.value = false }, 200)
  }, 300)
}

const setSortDefault = () => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    sortBy: 'sort_order',
    sortOrder: 'asc'
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const setSort = (sortBy: string) => {
  isUpdating.value = true
  emit('update:filterOptions', {
    ...props.filterOptions,
    sortBy,
    sortOrder: sortBy === 'sort_order' ? 'asc' : 'desc'
  })
  setTimeout(() => { isUpdating.value = false }, 200)
}

const handleStatKeyChange = (e: Event) => {
  emit('update:filterOptions', {
    ...props.filterOptions,
    statKey: (e.target as HTMLSelectElement).value
  })
}
</script>

<template>
  <div class="filter-bar">
    <!-- 分组筛选 -->
    <div class="filter-section">
      <span class="filter-label">分组</span>
      <div class="button-group">
        <button
          @click="handleGroupChange(null)"
          class="filter-button"
          :class="{ active: !filterOptions.group, isUpdating }"
        >
          全部
        </button>
        <button
          v-for="group in groups"
          :key="group"
          @click="handleGroupChange(group)"
          class="filter-button"
          :class="{ active: filterOptions.group === group, isUpdating }"
        >
          {{ group }}
        </button>
      </div>
    </div>

    <!-- 赛季筛选 -->
    <div class="filter-section">
      <span class="filter-label">赛季</span>
      <div class="button-group">
        <button
          @click="handleSeasonChange(null)"
          class="filter-button"
          :class="{ active: !filterOptions.season, isUpdating }"
        >
          全部
        </button>
        <button
          v-for="season in seasons"
          :key="season"
          @click="handleSeasonChange(season)"
          class="filter-button"
          :class="{ active: filterOptions.season === season, isUpdating }"
        >
          {{ season }}
        </button>
      </div>
    </div>

    <!-- 类型筛选 -->
    <div class="filter-section">
      <span class="filter-label">类型</span>
      <div class="button-group">
        <button
          @click="handleCategoryChange(null)"
          class="filter-button"
          :class="{ active: !filterOptions.category, isUpdating }"
        >
          全部
        </button>
        <button
          v-for="cat in CATEGORIES"
          :key="cat"
          @click="handleCategoryChange(cat)"
          class="filter-button"
          :class="{ active: filterOptions.category === cat, isUpdating }"
        >
          {{ cat }}
        </button>
      </div>
    </div>

    <!-- 属性筛选 -->
    <div class="filter-section">
      <span class="filter-label">属性</span>
      <div class="attribute-group">
        <button
          @click="handleAttributeChange(null)"
          class="attribute-button"
          :class="{ active: !filterOptions.attribute, isUpdating }"
        >
          全部
        </button>
        <button
          v-for="attr in ATTRIBUTES"
          :key="attr"
          @click="handleAttributeChange(attr)"
          class="attribute-icon-button"
          :class="{ active: filterOptions.attribute === attr, isUpdating }"
          :title="attr + '系'"
        >
          <img :src="getAttributeIconPath(attr)" :alt="attr" class="attribute-button-icon" />
        </button>
      </div>
    </div>

    <!-- 搜索 -->
    <div class="search-section">
      <span class="filter-label">搜索</span>
      <div class="search-box">
        <input
          type="text"
          :value="filterOptions.search"
          @input="handleSearchChange"
          placeholder="输入精灵名称"
          class="search-input"
        />
      </div>
    </div>

    <!-- 排序 -->
    <div class="sort-section">
      <span class="filter-label">排序</span>
      <div class="sort-button-group">
        <button
          @click="setSortDefault"
          class="sort-button"
          :class="{ active: filterOptions.sortBy === 'sort_order', isUpdating }"
        >
          默认排序
        </button>
        <button
          @click="setSort('stats')"
          class="sort-button"
          :class="{ active: filterOptions.sortBy === 'stats', isUpdating }"
        >
          种族值 ↓
        </button>
        <select
          v-if="filterOptions.sortBy === 'stats'"
          class="stat-select"
          :value="filterOptions.statKey || 'total'"
          @change="handleStatKeyChange"
        >
          <option value="total">种族值总和</option>
          <option value="hp">生命</option>
          <option value="atk">物攻</option>
          <option value="matk">魔攻</option>
          <option value="def">物防</option>
          <option value="mdef">魔防</option>
          <option value="spd">速度</option>
        </select>
        <button
          @click="setSort('star')"
          class="sort-button"
          :class="{ active: filterOptions.sortBy === 'star', isUpdating }"
        >
          星光值 ↓
        </button>
        <button
          @click="setSort('review')"
          class="sort-button"
          :class="{ active: filterOptions.sortBy === 'review', isUpdating }"
        >
          洛克贝 ↓
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.98) 0%, rgba(248, 249, 252, 0.95) 100%);
  border-radius: 28px;
  padding: 32px;
  box-shadow: 0 12px 40px rgba(15, 23, 42, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.95), 0 0 0 1px rgba(96, 165, 250, 0.12);
  display: flex;
  flex-direction: column;
  gap: 24px;
  margin-bottom: 36px;
  border: 2px solid rgba(96, 165, 250, 0.18);
}

.filter-section {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}

.filter-label {
  font-size: 14px;
  font-weight: 700;
  color: #1a1a2e;
  white-space: nowrap;
  min-width: 44px;
  letter-spacing: 0.3px;
}

.button-group {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.filter-button {
  padding: 10px 24px;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 700;
  border: 2px solid #e2e8f0;
  background: white;
  color: #475569;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  letter-spacing: 0.3px;
  position: relative;
  overflow: hidden;
}

.filter-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
  transition: left 0.5s;
}

.filter-button:hover::before {
  left: 100%;
}

.filter-button:hover {
  border-color: #3b82f6;
  color: #1a1a2e;
  transform: translateY(-3px);
  box-shadow: 0 8px 20px rgba(59, 130, 246, 0.2);
}

.filter-button:active {
  transform: translateY(-1px) scale(0.97);
}

.filter-button.active {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border-color: transparent;
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.45);
  animation: pulse-glow 2s ease-in-out infinite;
}

@keyframes pulse-glow {
  0%, 100% {
    box-shadow: 0 6px 20px rgba(59, 130, 246, 0.45);
  }
  50% {
    box-shadow: 0 6px 30px rgba(59, 130, 246, 0.7);
  }
}

.attribute-group {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.attribute-button {
  padding: 8px 20px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 700;
  border: 2px solid #e2e8f0;
  background: white;
  color: #475569;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  letter-spacing: 0.3px;
}

.attribute-button:hover {
  border-color: #3b82f6;
  color: #1a1a2e;
  transform: translateY(-3px);
  box-shadow: 0 8px 20px rgba(59, 130, 246, 0.2);
}

.attribute-button:active {
  transform: translateY(-1px) scale(0.97);
}

.attribute-button.active {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border-color: transparent;
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.45);
  animation: pulse-glow 2s ease-in-out infinite;
}

.attribute-icon-button {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: 3px solid #e2e8f0;
  background: white;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 5px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.attribute-icon-button:hover {
  transform: translateY(-4px) scale(1.1);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  border-color: #3b82f6;
}

.attribute-icon-button.active {
  border-color: #3b82f6;
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.5);
  transform: scale(1.15);
  animation: attribute-pulse 2s ease-in-out infinite;
}

@keyframes attribute-pulse {
  0%, 100% {
    box-shadow: 0 6px 20px rgba(59, 130, 246, 0.5);
    transform: scale(1.15);
  }
  50% {
    box-shadow: 0 6px 28px rgba(59, 130, 246, 0.7);
    transform: scale(1.18);
  }
}

.attribute-button-icon {
  width: 30px;
  height: 30px;
  object-fit: contain;
}

.search-section {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  min-width: 300px;
}

.search-box {
  flex: 1;
}

.search-input {
  width: 100%;
  padding: 14px 24px;
  border-radius: 24px;
  border: 2px solid #e2e8f0;
  font-size: 15px;
  transition: all 0.3s ease;
  outline: none;
  background: #fafbff;
  font-weight: 500;
}

.search-input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 5px rgba(59, 130, 246, 0.18);
  background: white;
}

.sort-section {
  display: flex;
  align-items: center;
  gap: 14px;
}

.sort-button-group {
  display: flex;
  gap: 8px;
}

.sort-button {
  padding: 10px 24px;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 700;
  border: 2px solid #e2e8f0;
  background: white;
  color: #475569;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  letter-spacing: 0.3px;
  position: relative;
  overflow: hidden;
}

.sort-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
  transition: left 0.5s;
}

.sort-button:hover::before {
  left: 100%;
}

.sort-button:hover {
  border-color: #3b82f6;
  color: #1a1a2e;
  transform: translateY(-3px);
  box-shadow: 0 8px 20px rgba(59, 130, 246, 0.2);
}

.sort-button:active {
  transform: translateY(-1px) scale(0.97);
}

.sort-button.active {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border-color: transparent;
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.45);
  animation: pulse-glow 2s ease-in-out infinite;
}

.stat-select {
  height: 40px;
  padding: 0 12px;
  border-radius: 13px;
  border: 1.5px solid rgba(96, 165, 250, 0.42);
  background: #ffffff;
  color: #0f172a;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  outline: none;
}

.stat-select:focus {
  border-color: #38bdf8;
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.18);
}

.isUpdating {
  opacity: 0.7;
  pointer-events: none;
}

/* ======== 移动端适配 ======== */
@media (max-width: 768px) {
  .filter-bar {
    padding: 16px;
    gap: 16px;
    border-radius: 18px;
    margin-bottom: 20px;
  }

  .filter-section,
  .search-section,
  .sort-section {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
    width: 100%;
    min-width: 0;
  }

  .filter-label {
    font-size: 13px;
    min-width: 0;
  }

  .button-group {
    gap: 8px;
    min-width: 0;
  }

  .filter-button {
    padding: 8px 16px;
    font-size: 13px;
  }

  .attribute-group {
    gap: 6px;
    min-width: 0;
  }

  .attribute-button {
    padding: 7px 14px;
    font-size: 12px;
  }

  .attribute-icon-button {
    width: 40px;
    height: 40px;
    padding: 4px;
    border-width: 2px;
  }

  .attribute-button-icon {
    width: 26px;
    height: 26px;
  }

  .search-box {
    width: 100%;
    min-width: 0;
  }

  .search-input {
    width: 100%;
    padding: 12px 16px;
    font-size: 14px;
    min-width: 0;
  }

  .sort-button-group {
    flex-wrap: wrap;
    gap: 6px;
    min-width: 0;
  }

  .sort-button {
    flex: 1 1 auto;
    min-width: 0;
    padding: 8px 14px;
    font-size: 13px;
  }
}

@media (max-width: 480px) {
  .filter-bar {
    padding: 12px;
    gap: 12px;
    border-radius: 14px;
    margin-bottom: 16px;
  }

  .filter-label {
    font-size: 12px;
  }

  .filter-button {
    padding: 7px 12px;
    font-size: 12px;
  }

  .attribute-button {
    padding: 6px 10px;
    font-size: 11px;
  }

  .attribute-icon-button {
    width: 34px;
    height: 34px;
  }

  .attribute-button-icon {
    width: 22px;
    height: 22px;
  }

  .search-input {
    padding: 10px 14px;
    font-size: 13px;
  }

  .sort-button {
    padding: 7px 10px;
    font-size: 12px;
  }
}
</style>
