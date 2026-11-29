<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import type { Pet } from '@/types'
import { getGroupColor } from '@/utils/constants/groupColors'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'
import AppIcon from '@/components/ui/AppIcon.vue'

interface Props {
    pet: Pet | null
    pets: Pet[]
    visible: boolean
}

const props = defineProps<Props>()
const emit = defineEmits<{
    close: []
}>()

const currentPet = ref<Pet | null>(null)
const isSwitching = ref(false)
const direction = ref<'next' | 'prev'>('next')
const touchStartX = ref(0)
const touchEndX = ref(0)
const swipeThreshold = 50

const rockBellIcon = '/images/game_props/洛克贝.png'
const starIcon = '/images/game_props/星光值.png'

const currentIndex = computed(() => {
    if (!currentPet.value) return 0
    return props.pets.findIndex(p => p.id === currentPet.value!.id)
})

const stageColorMap: Record<string, string> = {
    'I阶段': '#34d399',
    'II阶段': '#60a5fa',
    'III阶段': '#c084fc',
    '首领化': '#fb7185'
}

const STAT_META = [
    { key: 'hp', label: '生命', code: 'HP' },
    { key: 'atk', label: '物攻', code: 'ATK' },
    { key: 'matk', label: '魔攻', code: 'MATK' },
    { key: 'def', label: '物防', code: 'DEF' },
    { key: 'mdef', label: '魔防', code: 'MDEF' },
    { key: 'spd', label: '速度', code: 'SPD' }
] as const

function getStageColor(stage: string): string {
    return stageColorMap[stage] || '#94a3b8'
}

function pad(n: number): string {
    return n < 10 ? `0${n}` : String(n)
}

const dexText = computed(() => {
    if (!currentPet.value) return ''
    return currentPet.value.dex_number || pad(currentIndex.value + 1)
})

const statRows = computed(() => {
    const stats = currentPet.value?.stats || {}
    if (!stats || typeof stats !== 'object') return []
    return STAT_META
        .map(meta => ({ ...meta, value: Number((stats as Record<string, number>)[meta.key] || 0) }))
        .filter(row => row.value > 0)
})

const statTotal = computed(() => {
    const stats = currentPet.value?.stats as Record<string, number> | undefined
    if (!stats) return 0
    if (stats.total) return Number(stats.total)
    return statRows.value.reduce((sum, row) => sum + row.value, 0)
})

const statMax = computed(() => Math.max(120, ...statRows.value.map(r => r.value)))

function barWidth(value: number): string {
    return `${Math.max(6, Math.round((value / statMax.value) * 100))}%`
}

const heroImage = computed(() => currentPet.value?.portrait_url || currentPet.value?.image_url || '')

const handleClose = () => {
    emit('close')
}

const switchPet = (newIdx: number) => {
    if (props.pets.length === 0 || isSwitching.value) return
    isSwitching.value = true
    setTimeout(() => {
        currentPet.value = props.pets[newIdx]
        isSwitching.value = false
    }, 180)
}

const prevPet = () => {
    const idx = currentIndex.value
    direction.value = 'prev'
    switchPet(idx > 0 ? idx - 1 : props.pets.length - 1)
}

const nextPet = () => {
    const idx = currentIndex.value
    direction.value = 'next'
    switchPet(idx < props.pets.length - 1 ? idx + 1 : 0)
}

const onKeyDown = (e: KeyboardEvent) => {
    if (!props.visible) return
    if (e.key === 'ArrowLeft') {
        e.preventDefault()
        prevPet()
    } else if (e.key === 'ArrowRight') {
        e.preventDefault()
        nextPet()
    } else if (e.key === 'Escape') {
        handleClose()
    }
}

const onTouchStart = (e: TouchEvent) => {
    touchStartX.value = e.changedTouches[0].screenX
}

const onTouchEnd = (e: TouchEvent) => {
    touchEndX.value = e.changedTouches[0].screenX
    const diff = touchStartX.value - touchEndX.value
    if (Math.abs(diff) > swipeThreshold) {
        if (diff > 0) nextPet()
        else prevPet()
    }
}

watch(() => props.pet, (newPet) => {
    if (newPet) currentPet.value = newPet
})

watch(() => props.visible, (newVisible) => {
    if (newVisible && props.pet) currentPet.value = props.pet
})

onMounted(() => {
    window.addEventListener('keydown', onKeyDown)
})

onUnmounted(() => {
    window.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
    <div v-if="visible && currentPet" class="pet-modal" @click="handleClose">
        <div class="pet-panel" @click.stop @touchstart="onTouchStart" @touchend="onTouchEnd">
            <button class="nav-btn nav-prev" @click.stop="prevPet" title="上一只" aria-label="上一只">
                <AppIcon name="chevron-left" :size="20" :stroke-width="2" />
            </button>

            <div class="panel-frame">
                <div class="panel-aura" :style="{ background: `radial-gradient(circle at 88% 6%, ${getGroupColor(currentPet.group)}26, transparent 58%)` }"></div>

                <header class="panel-head">
                    <div class="head-left">
                        <span class="dex-badge">#{{ dexText }}</span>
                        <h2 class="pet-name">{{ currentPet.name }}</h2>
                        <span class="group-pill" :style="{ '--pill': getGroupColor(currentPet.group) }">{{ currentPet.group }}</span>
                        <span class="stage-pill" :style="{ '--pill': getStageColor(currentPet.stage) }">{{ currentPet.stage }}</span>
                    </div>
                    <div class="head-right">
                        <span class="head-index">{{ pad(currentIndex + 1) }}<i>/</i>{{ pets.length }}</span>
                        <button class="close-btn" @click="handleClose" aria-label="关闭">
                            <AppIcon name="x" :size="16" :stroke-width="2" />
                        </button>
                    </div>
                </header>

                <div class="panel-body" :class="[isSwitching ? 'is-switching' : '', `dir-${direction}`]">
                    <!-- 左：立绘 + 基础信息 -->
                    <section class="visual">
                        <div class="image-stage">
                            <span class="stage-halo"></span>
                            <img :src="heroImage" :alt="currentPet.name" class="pet-portrait" />
                        </div>

                        <div class="attr-list" v-if="currentPet.attributes && currentPet.attributes.length">
                            <span v-for="attr in currentPet.attributes" :key="attr" class="attr-chip">
                                <img :src="getAttributeIconPath(attr)" :alt="attr" />
                                {{ attr }}
                            </span>
                        </div>

                        <div class="egg-card" v-if="currentPet.egg_image">
                            <span class="egg-label">异色蛋</span>
                            <img class="egg-img" :src="currentPet.egg_image" :alt="`${currentPet.name} 异色蛋`" loading="lazy" />
                        </div>

                        <div class="reward-grid">
                            <div class="reward">
                                <span class="reward-key">星光值</span>
                                <span class="reward-val">
                                    <img class="star-icon" :src="starIcon" alt="星光值" />
                                    {{ currentPet.star_value || '—' }}
                                </span>
                            </div>
                            <div class="reward">
                                <span class="reward-key">回顾获得</span>
                                <span class="reward-val">
                                    {{ currentPet.review_price || '—' }}
                                    <img v-if="currentPet.review_price" class="coin-icon sm" :src="rockBellIcon" alt="洛克贝" />
                                </span>
                            </div>
                        </div>
                    </section>

                    <!-- 右：资料 -->
                    <section class="info">
                        <div class="stat-grid">
                            <div class="stat">
                                <span class="stat-key">图鉴编号</span>
                                <span class="stat-val">#{{ dexText }}</span>
                            </div>
                            <div class="stat">
                                <span class="stat-key">属性</span>
                                <span class="stat-val">{{ currentPet.attributes.length ? currentPet.attributes.join(' / ') : '未标注' }}</span>
                            </div>
                            <div class="stat">
                                <span class="stat-key">阶段</span>
                                <span class="stat-val" :style="{ color: getStageColor(currentPet.stage) }">{{ currentPet.stage }}</span>
                            </div>
                            <div class="stat">
                                <span class="stat-key">登场赛季</span>
                                <span class="stat-val season">{{ currentPet.season || '常驻' }}</span>
                            </div>
                        </div>

                        <div v-if="currentPet.trait_name" class="trait-card">
                            <div class="trait-icon-wrap">
                                <img v-if="currentPet.trait_icon" class="trait-icon" :src="currentPet.trait_icon" :alt="currentPet.trait_name" loading="lazy" />
                                <span v-else class="trait-icon-fallback"><AppIcon name="sparkles" :size="20" /></span>
                                <span class="trait-badge">特性</span>
                            </div>
                            <div class="trait-body">
                                <h4 class="trait-name">{{ currentPet.trait_name }}</h4>
                                <p class="trait-desc">{{ currentPet.trait_desc || '暂无特性说明' }}</p>
                            </div>
                        </div>

                        <div v-if="statRows.length" class="stats-panel">
                            <div class="stats-head">
                                <span class="stats-title">种族值</span>
                                <span class="stats-total">{{ statTotal }}</span>
                            </div>
                            <div class="stats-list">
                                <div v-for="row in statRows" :key="row.key" class="stat-row">
                                    <span class="stat-name">
                                        <span class="stat-ico-badge" :class="`stat-ico--${row.key}`">
                                            <img class="stat-ico" :src="`/images/stat-icons/${row.key}.png`" :alt="row.label" loading="lazy" />
                                        </span>
                                        {{ row.label }}<i>{{ row.code }}</i>
                                    </span>
                                    <span class="stat-track"><span class="stat-fill" :style="{ width: barWidth(row.value) }"></span></span>
                                    <span class="stat-number">{{ row.value }}</span>
                                </div>
                            </div>
                            <div class="stats-foot">
                                <span class="foot-cell"><AppIcon name="ruler" :size="14" /> 身高/体重：{{ currentPet.height_weight || '—' }}</span>
                                <span class="foot-cell"><AppIcon name="package" :size="14" /> 蛋组：{{ currentPet.egg_group || '—' }}</span>
                            </div>
                        </div>

                        <div class="text-block">
                            <h4 class="block-title">图鉴记载</h4>
                            <p class="desc-text">{{ currentPet.description || '暂无图鉴记载' }}</p>
                        </div>
                    </section>
                </div>
            </div>

            <button class="nav-btn nav-next" @click.stop="nextPet" title="下一只" aria-label="下一只">
                <AppIcon name="chevron-right" :size="20" :stroke-width="2" />
            </button>
        </div>
    </div>
</template>

<style scoped>
.pet-modal {
    position: fixed;
    inset: 0;
    z-index: 1000;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 26px;
    background: rgba(15, 23, 42, 0.46);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    animation: petModalFade 0.24s ease;
}

@keyframes petModalFade {
    from { opacity: 0; }
    to { opacity: 1; }
}

.pet-panel {
    position: relative;
    width: 100%;
    max-width: 1340px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.panel-frame {
    position: relative;
    width: 100%;
    min-height: min(760px, calc(100vh - 52px));
    max-height: calc(100vh - 52px);
    border-radius: 24px;
    overflow-x: hidden;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: rgba(59, 130, 246, 0.35) transparent;
    background: linear-gradient(160deg, #ffffff 0%, #f5faff 46%, #e9f3ff 100%);
    border: 1px solid rgba(59, 130, 246, 0.2);
    box-shadow: 0 28px 70px rgba(30, 64, 175, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    animation: petPanelIn 0.36s cubic-bezier(0.22, 0.8, 0.3, 1);
}

@keyframes petPanelIn {
    from { opacity: 0; transform: translateY(22px) scale(0.975); }
    to { opacity: 1; transform: translateY(0) scale(1); }
}

.panel-aura {
    position: absolute;
    inset: 0;
    pointer-events: none;
}

.panel-head {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 20px 26px 16px;
    border-bottom: 1px solid rgba(59, 130, 246, 0.14);
}

.head-left {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}

.dex-badge {
    padding: 3px 10px;
    border-radius: 8px;
    background: #fef3c7;
    border: 1px solid rgba(234, 179, 8, 0.45);
    color: #92400e;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1px;
    font-variant-numeric: tabular-nums;
}

.pet-name {
    margin: 0;
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #0f172a;
    line-height: 1.15;
    font-family: 'Noto Serif SC', 'Noto Sans SC', sans-serif;
}

.group-pill,
.stage-pill {
    padding: 3px 11px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    color: color-mix(in srgb, var(--pill) 58%, #0f172a);
    background: color-mix(in srgb, var(--pill) 15%, #ffffff);
    border: 1px solid color-mix(in srgb, var(--pill) 36%, transparent);
    white-space: nowrap;
}

.head-right {
    display: flex;
    align-items: center;
    gap: 12px;
}

.head-index {
    font-size: 16px;
    font-weight: 800;
    color: #334155;
    font-variant-numeric: tabular-nums;
    letter-spacing: 1px;
}

.head-index i {
    font-style: normal;
    margin: 0 3px;
    color: #94a3b8;
    font-weight: 500;
}

.close-btn {
    width: 34px;
    height: 34px;
    border-radius: 11px;
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: rgba(255, 255, 255, 0.8);
    color: #475569;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: background 0.2s ease, border-color 0.2s ease, color 0.2s ease;
}

.close-btn:hover {
    background: #fef2f2;
    border-color: rgba(248, 113, 113, 0.6);
    color: #dc2626;
}

.panel-body {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: 380px minmax(0, 1fr);
    gap: 30px;
    padding: 26px 30px 30px;
    transition: opacity 0.16s ease, transform 0.16s ease;
}

.panel-body.is-switching {
    opacity: 0;
    transform: translateX(8px);
}

.panel-body.dir-prev.is-switching {
    transform: translateX(-8px);
}

/* 左侧 */
.visual {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.image-stage {
    position: relative;
    aspect-ratio: 1 / 1;
    border-radius: 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    background:
        radial-gradient(circle at 50% 42%, rgba(56, 189, 248, 0.2) 0%, rgba(240, 249, 255, 0) 66%),
        linear-gradient(160deg, #ffffff 0%, #eaf5ff 100%);
    border: 1px solid rgba(59, 130, 246, 0.16);
    overflow: hidden;
}

.stage-halo {
    position: absolute;
    width: 72%;
    height: 72%;
    border-radius: 50%;
    border: 1px dashed rgba(14, 165, 233, 0.32);
    animation: ringSpin 30s linear infinite;
}

@keyframes ringSpin {
    to { transform: rotate(360deg); }
}

.pet-portrait {
    position: relative;
    z-index: 2;
    width: 96%;
    height: 96%;
    object-fit: contain;
    filter: drop-shadow(0 14px 20px rgba(30, 64, 175, 0.22));
    transition: transform 0.36s cubic-bezier(0.22, 0.8, 0.3, 1);
}

.image-stage:hover .pet-portrait {
    transform: translateY(-4px) scale(1.03);
}

.attr-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.attr-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px 5px 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(59, 130, 246, 0.18);
    font-size: 12px;
    font-weight: 700;
    color: #334155;
}

.attr-chip img {
    width: 18px;
    height: 18px;
    object-fit: contain;
}

.egg-card {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 14px;
    background: linear-gradient(135deg, #fff7ec 0%, #ffeede 100%);
    border: 1px solid rgba(251, 191, 36, 0.4);
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.6);
}

.egg-label {
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #b45309;
}

.egg-img {
    width: 64px;
    height: 64px;
    margin-left: auto;
    object-fit: contain;
    filter: drop-shadow(0 6px 10px rgba(180, 120, 20, 0.28));
    transition: transform 0.3s cubic-bezier(0.22, 0.8, 0.3, 1);
}

.egg-card:hover .egg-img {
    transform: scale(1.1) rotate(-4deg);
}

.coin-icon {
    width: 22px;
    height: 22px;
    object-fit: contain;
}

.coin-icon.sm {
    width: 22px;
    height: 22px;
    vertical-align: -4px;
}

.star-icon {
    width: 24px;
    height: 24px;
    object-fit: contain;
    vertical-align: -5px;
}

.reward-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
}

.reward {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 10px 14px;
    border-radius: 13px;
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(59, 130, 246, 0.16);
}

.reward-key {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 12.5px;
    font-weight: 700;
    color: #64748b;
}

.reward-val {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 19px;
    font-weight: 800;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

/* 右侧 */
.info {
    display: flex;
    flex-direction: column;
    gap: 14px;
    min-width: 0;
}

.stat-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
}

.stat {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding: 11px 13px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(59, 130, 246, 0.14);
}

.stat-key {
    font-size: 11px;
    color: #64748b;
}

.stat-val {
    font-size: 14px;
    font-weight: 700;
    color: #1e293b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.stat-val.season {
    color: #0284c7;
}

.trait-card {
    display: flex;
    gap: 14px;
    padding: 14px 16px;
    border-radius: 15px;
    background: linear-gradient(135deg, #fffaf0 0%, #fff7e6 100%);
    border: 1px solid rgba(234, 179, 8, 0.34);
}

.trait-icon-wrap {
    position: relative;
    flex: 0 0 64px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.trait-icon {
    width: 58px;
    height: 58px;
    object-fit: contain;
    filter: drop-shadow(0 4px 8px rgba(160, 110, 20, 0.25));
}

.trait-icon-fallback {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 54px;
    height: 54px;
    border-radius: 50%;
    background: #fde68a;
    color: #92400e;
}

.trait-badge {
    position: absolute;
    top: -2px;
    left: -6px;
    padding: 1px 8px;
    border-radius: 999px;
    background: #eac16f;
    color: #4a3712;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1px;
    box-shadow: 0 2px 6px rgba(160, 110, 20, 0.28);
}

.trait-body {
    min-width: 0;
    padding-top: 2px;
}

.trait-name {
    margin: 0 0 4px;
    font-size: 15px;
    font-weight: 800;
    color: #92400e;
}

.trait-desc {
    margin: 0;
    font-size: 12.5px;
    line-height: 1.7;
    color: #7c5a20;
}

.stats-panel {
    border-radius: 15px;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(59, 130, 246, 0.16);
    padding: 16px 18px 18px;
    box-shadow: 0 6px 18px rgba(30, 64, 175, 0.06);
}

.stats-head {
    display: flex;
    align-items: center;
    gap: 10px;
    padding-bottom: 12px;
    border-bottom: 1px dashed rgba(59, 130, 246, 0.2);
}

.stats-title {
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #0284c7;
}

.stats-total {
    margin-left: auto;
    font-size: 28px;
    font-weight: 800;
    color: #f59e0b;
    font-variant-numeric: tabular-nums;
    line-height: 1;
}

.stats-list {
    display: flex;
    flex-direction: column;
    gap: 11px;
    padding: 14px 0 12px;
}

.stat-row {
    display: flex;
    align-items: center;
    gap: 12px;
    min-height: 24px;
}

.stat-name {
    flex: 0 0 118px;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 700;
    color: #334155;
}

/* wiki 素材是白色图标，需用彩色底衬托 */
.stat-ico-badge {
    width: 30px;
    height: 30px;
    border-radius: 9px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.28);
}

.stat-ico {
    width: 20px;
    height: 20px;
    object-fit: contain;
    display: block;
}

.stat-ico--hp {
    background: linear-gradient(135deg, #f87171, #ef4444);
}

.stat-ico--atk {
    background: linear-gradient(135deg, #fbbf24, #f97316);
}

.stat-ico--matk {
    background: linear-gradient(135deg, #a78bfa, #8b5cf6);
}

.stat-ico--def {
    background: linear-gradient(135deg, #60a5fa, #2563eb);
}

.stat-ico--mdef {
    background: linear-gradient(135deg, #22d3ee, #0891b2);
}

.stat-ico--spd {
    background: linear-gradient(135deg, #34d399, #10b981);
}

.stat-name i {
    display: inline-block;
    margin-left: 5px;
    font-style: normal;
    font-size: 9.5px;
    color: #94a3b8;
    letter-spacing: 0.5px;
}

.stat-track {
    flex: 1;
    height: 14px;
    border-radius: 999px;
    background: #e6eef8;
    overflow: hidden;
    box-shadow: inset 0 1px 2px rgba(30, 64, 175, 0.08);
}

.stat-fill {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, #67e8f9 0%, #38bdf8 55%, #818cf8 100%);
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.45);
}

.stat-number {
    flex: 0 0 42px;
    text-align: right;
    font-size: 14px;
    font-weight: 800;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

.stats-foot {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 20px;
    padding-top: 12px;
    border-top: 1px dashed rgba(59, 130, 246, 0.2);
}

.foot-cell {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: #64748b;
}

.text-block {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.block-title {
    margin: 0;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1.5px;
    color: #0284c7;
    display: flex;
    align-items: center;
    gap: 8px;
}

.block-title::before {
    content: '';
    width: 3px;
    height: 12px;
    border-radius: 2px;
    background: linear-gradient(180deg, #22d3ee, #3b82f6);
}

.desc-text {
    margin: 0;
    padding: 12px 14px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(59, 130, 246, 0.12);
    font-size: 13px;
    line-height: 1.85;
    color: #334155;
}

/* 左右切换按钮 */
.nav-btn {
    flex-shrink: 0;
    width: 46px;
    height: 46px;
    border-radius: 50%;
    border: 1px solid rgba(59, 130, 246, 0.3);
    background: rgba(255, 255, 255, 0.9);
    color: #0369a1;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    backdrop-filter: blur(8px);
    box-shadow: 0 8px 22px rgba(30, 64, 175, 0.16);
    transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease;
    z-index: 3;
}

.nav-prev { margin-right: 14px; }
.nav-next { margin-left: 14px; }

.nav-btn:hover {
    background: #e0f7ff;
    transform: scale(1.08);
    box-shadow: 0 12px 28px rgba(14, 165, 233, 0.26);
}

.nav-btn:active {
    transform: scale(0.94);
}

/* 响应式 */
@media (max-width: 1024px) {
    .panel-body {
        grid-template-columns: 280px minmax(0, 1fr);
        gap: 18px;
        padding: 18px 20px 22px;
    }

    .pet-name { font-size: 22px; }
    .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 860px) {
    .pet-modal {
        padding: 12px;
        align-items: flex-start;
        overflow-y: auto;
    }

    .panel-frame {
        max-height: none;
    }

    .nav-btn {
        position: absolute;
        top: 50%;
        transform: translateY(-50%);
        width: 38px;
        height: 38px;
    }

    .nav-prev { left: -6px; margin: 0; }
    .nav-next { right: -6px; margin: 0; }

    .panel-body {
        grid-template-columns: 1fr;
    }

    .image-stage {
        max-width: 240px;
        margin: 0 auto;
    }
}

@media (max-width: 480px) {
    .panel-head { padding: 14px 14px 12px; }
    .pet-name { font-size: 19px; }
    .dex-badge { font-size: 11px; }
    .head-index { font-size: 14px; }
    .panel-body { padding: 14px; gap: 14px; }
    .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .image-stage { max-width: 190px; }
    .stats-foot { gap: 4px 10px; }
}

@media (prefers-reduced-motion: reduce) {
    .pet-modal,
    .panel-frame,
    .stage-halo {
        animation: none !important;
    }

    .pet-portrait,
    .panel-body {
        transition: none !important;
    }
}
</style>
