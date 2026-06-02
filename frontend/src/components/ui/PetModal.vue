<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import type { Pet } from '@/types'
import { getGroupColor } from '@/utils/constants/groupColors'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'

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
const isFadingOut = ref(false)
const touchStartX = ref(0)
const touchEndX = ref(0)
const swipeThreshold = 50

const currentIndex = computed(() => {
    if (!currentPet.value) return 0
    return props.pets.findIndex(p => p.id === currentPet.value!.id)
})

const stageColorMap: Record<string, string> = {
    'I阶段': '#10B981',
    'II阶段': '#3B82F6',
    'III阶段': '#8B5CF6',
    '首领化': '#EF4444',
}

function getStageColor(stage: string): string {
    return stageColorMap[stage] || '#6B7280'
}

const handleClose = () => {
    emit('close')
}

const switchPet = (newIdx: number) => {
    if (props.pets.length === 0) return
    isFadingOut.value = true
    setTimeout(() => {
        currentPet.value = props.pets[newIdx]
        isFadingOut.value = false
    }, 200)
}

const prevPet = () => {
    const idx = currentIndex.value
    const newIdx = idx > 0 ? idx - 1 : props.pets.length - 1
    switchPet(newIdx)
}

const nextPet = () => {
    const idx = currentIndex.value
    const newIdx = idx < props.pets.length - 1 ? idx + 1 : 0
    switchPet(newIdx)
}

// 键盘事件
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

// 触摸事件
const onTouchStart = (e: TouchEvent) => {
    touchStartX.value = e.changedTouches[0].screenX
}

const onTouchEnd = (e: TouchEvent) => {
    touchEndX.value = e.changedTouches[0].screenX
    const diff = touchStartX.value - touchEndX.value
    if (Math.abs(diff) > swipeThreshold) {
        if (diff > 0) {
            nextPet()
        } else {
            prevPet()
        }
    }
}

watch(() => props.pet, (newPet) => {
    if (newPet) {
        currentPet.value = newPet
    }
})

watch(() => props.visible, (newVisible) => {
    if (newVisible && props.pet) {
        currentPet.value = props.pet
    }
})

onMounted(() => {
    window.addEventListener('keydown', onKeyDown)
})

onUnmounted(() => {
    window.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
    <div v-if="visible && currentPet" class="modal-overlay" @click="handleClose">
        <div class="modal-wrapper" @click.stop @touchstart="onTouchStart" @touchend="onTouchEnd">
            <!-- 左侧翻页按钮 -->
            <button class="side-nav-button left-nav" @click="prevPet" title="上一只">
                <span class="side-nav-arrow">&#8249;</span>
            </button>

            <div class="modal-container">
                <div class="modal-header">
                    <h2 class="modal-title">
                        <img :src="'/images/game_props/爱心鸭.png'" alt="详情" class="title-icon" />
                        精灵详情
                    </h2>
                    <button class="close-button" @click="handleClose">&times;</button>
                </div>

                <div class="modal-content" :class="{ fading: isFadingOut }">
                    <div class="pet-detail">
                        <!-- 左侧区域 -->
                        <div class="pet-left-section">
                            <div class="pet-image-box">
                                <img :src="currentPet.image_url" :alt="currentPet.name" class="detail-image" />
                                <div class="image-glow"></div>
                            </div>

                            <div v-if="currentPet.attributes && currentPet.attributes.length > 0" class="attributes-section">
                                <h4 class="section-title">
                                    <img :src="'/images/game_props/万能血脉.png'" alt="属性" class="section-icon" />
                                    精灵属性
                                </h4>
                                <div class="attribute-tags">
                                    <div v-for="attr in currentPet.attributes" :key="attr" class="attribute-tag">
                                        <img :src="getAttributeIconPath(attr)" :alt="attr" class="attribute-icon-small" />
                                        <span class="attribute-name">{{ attr }}系</span>
                                    </div>
                                </div>
                            </div>

                            <div class="price-info">
                                <img :src="'/images/game_props/洛克贝.png'" alt="价格" class="price-icon-img" />
                                <div class="price-text-wrapper">
                                    <span class="price-label">购买价格</span>
                                    <span class="price-value-large">{{ currentPet.price }}</span>
                                </div>
                            </div>
                        </div>

                        <!-- 右侧区域 -->
                        <div class="pet-info-section">
                            <div class="pet-header">
                                <img :src="'/images/game_props/命定牌.png'" alt="精灵" class="pet-name-icon" />
                                <h3 class="pet-name-large">{{ currentPet.name }}</h3>
                                <span class="group-badge" :style="{ background: getGroupColor(currentPet.group) }">
                                    {{ currentPet.group }}
                                </span>
                            </div>

                            <!-- 信息卡片 -->
                            <div class="info-cards">
                                <div class="info-card">
                                    <span class="info-label">编号</span>
                                    <span class="info-value">#{{ currentIndex + 1 }}</span>
                                </div>
                                <div class="info-card">
                                    <span class="info-label">分组</span>
                                    <span class="info-value">{{ currentPet.group }}</span>
                                </div>
                                <div class="info-card">
                                    <span class="info-label">排序</span>
                                    <span class="info-value">{{ currentPet.sort_order }}</span>
                                </div>
                                <div class="info-card">
                                    <span class="info-label">阶段</span>
                                    <span class="info-value stage-value" :style="{ color: getStageColor(currentPet.stage) }">
                                        {{ currentPet.stage }}
                                    </span>
                                </div>
                            </div>

                            <div class="abilities-section">
                                <h4 class="section-title">
                                    <img :src="'/images/game_props/普通技能书.png'" alt="能力" class="section-icon" />
                                    能力特点
                                </h4>
                                <div class="abilities-content">
                                    <ul v-if="currentPet.abilities && currentPet.abilities.length > 0" class="abilities-list">
                                        <li v-for="(ability, index) in currentPet.abilities" :key="index">
                                            {{ ability }}
                                        </li>
                                    </ul>
                                    <p v-else class="empty-hint">暂无能力特点信息</p>
                                </div>
                            </div>

                            <div class="description-section">
                                <h4 class="section-title">
                                    <img :src="'/images/game_props/同心牌.png'" alt="描述" class="section-icon" />
                                    精灵描述
                                </h4>
                                <p class="description-text">{{ currentPet.description || '暂无描述信息' }}</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 右侧翻页按钮 -->
            <button class="side-nav-button right-nav" @click="nextPet" title="下一只">
                <span class="side-nav-arrow">&#8250;</span>
            </button>
        </div>

        <!-- 页码指示器 -->
        <div class="page-indicator">
            第 {{ currentIndex + 1 }} 只 / 共 {{ pets.length }} 只
        </div>

        <!-- 移动端滑动提示 -->
        <div class="swipe-hint">
            <span class="swipe-icon">&#128072;</span>
            左右滑动切换
            <span class="swipe-icon">&#128073;</span>
        </div>
    </div>
</template>

<style scoped>
.modal-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(135deg, rgba(15, 23, 42, 0.92) 0%, rgba(15, 35, 64, 0.94) 100%);
    backdrop-filter: blur(18px);
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    z-index: 1000;
    padding: 24px;
    animation: overlayFadeIn 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes overlayFadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.modal-wrapper {
    display: flex;
    align-items: center;
    gap: 0;
    max-width: 860px;
    width: 100%;
    position: relative;
}

.modal-container {
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.98) 0%, rgba(248, 250, 252, 0.95) 100%);
    border-radius: 28px;
    width: 100%;
    min-width: 0;
    box-shadow:
        0 40px 120px rgba(15, 23, 42, 0.55),
        0 0 0 1px rgba(59, 130, 246, 0.15) inset,
        0 0 100px rgba(59, 130, 246, 0.08);
    position: relative;
    animation: modalSlideUp 0.5s cubic-bezier(0.34, 1.56, 0.64, 1);
    border: 2px solid rgba(96, 165, 250, 0.2);
    flex-shrink: 1;
    overflow: hidden;
}

@keyframes modalSlideUp {
    from {
        opacity: 0;
        transform: translateY(45px) scale(0.95);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

.modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 32px;
    border-bottom: 2px solid transparent;
    border-image: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent) 1;
    background: linear-gradient(135deg, #3b82f6 0%, #2563eb 50%, #1d4ed8 100%);
    border-radius: 28px 28px 0 0;
}

.modal-title {
    font-size: 20px;
    font-weight: 800;
    color: #ffffff;
    margin: 0;
    letter-spacing: 1.8px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.title-icon {
    width: 36px;
    height: 36px;
    object-fit: contain;
}

.title-icon:active {
    transform: scale(0.92);
}

.close-button {
    background: rgba(255, 255, 255, 0.14);
    border: 2px solid rgba(96, 165, 250, 0.35);
    width: 38px;
    height: 38px;
    border-radius: 50%;
    font-size: 26px;
    font-weight: 300;
    color: white;
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
    display: flex;
    align-items: center;
    justify-content: center;
    line-height: 1;
}

.close-button:hover {
    background: rgba(239, 68, 68, 0.95);
    border-color: rgba(239, 68, 68, 0.95);
    transform: rotate(90deg) scale(1.12);
    box-shadow: 0 8px 28px rgba(239, 68, 68, 0.45);
}

.modal-content {
    padding: 24px 28px 28px 28px;
    transition: opacity 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.modal-content.fading {
    opacity: 0;
}

.pet-detail {
    display: flex;
    gap: 24px;
    align-items: stretch;
    height: 480px;
}

/* 左右翻页按钮 */
.side-nav-button {
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 6px;
    width: 48px;
    height: 110px;
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.18) 0%, rgba(37, 99, 235, 0.22) 100%);
    border: 2px solid rgba(96, 165, 250, 0.3);
    border-radius: 14px;
    color: #93c5fd;
    cursor: pointer;
    transition: all 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
    backdrop-filter: blur(10px);
}

.left-nav {
    margin-right: -8px;
}

.right-nav {
    margin-left: -8px;
}

.side-nav-button:hover {
    background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
    border-color: #60a5fa;
    color: white;
    transform: scale(1.05);
    box-shadow: 0 16px 44px rgba(37, 99, 235, 0.55);
}

.side-nav-button:active {
    transform: scale(0.95);
}

.side-nav-arrow {
    font-size: 32px;
    font-weight: 300;
    line-height: 1;
}

/* 左侧区域 */
.pet-left-section {
    display: flex;
    flex-direction: column;
    gap: 12px;
    width: 280px;
    flex-shrink: 0;
}

.pet-image-box {
    background: linear-gradient(145deg, #eff6ff 0%, #dbeafe 30%, #e0f2fe 70%, #f0f9ff 100%);
    border-radius: 20px;
    padding: 20px;
    display: flex;
    justify-content: center;
    align-items: center;
    box-shadow: 0 14px 38px rgba(15, 23, 42, 0.15), inset 0 2px 0 rgba(255, 255, 255, 0.95);
    position: relative;
    overflow: hidden;
    border: 2px solid rgba(96, 165, 250, 0.18);
    aspect-ratio: 1 / 1;
    flex-shrink: 0;
    max-height: 280px;
}

.image-glow {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 200%;
    height: 200%;
    transform: translate(-50%, -50%);
    background: radial-gradient(circle, rgba(96, 165, 250, 0.15) 0%, transparent 60%);
    animation: glowPulse 3.5s ease-in-out infinite;
    pointer-events: none;
}

@keyframes glowPulse {
    0%, 100% { opacity: 0.5; transform: translate(-50%, -50%) scale(1); }
    50% { opacity: 0.9; transform: translate(-50%, -50%) scale(1.15); }
}

.detail-image {
    width: 100%;
    height: 100%;
    aspect-ratio: 1 / 1;
    object-fit: contain;
    border-radius: 16px;
    position: relative;
    z-index: 1;
    filter: drop-shadow(0 14px 28px rgba(15, 23, 42, 0.18));
    transition: all 0.45s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.detail-image:hover {
    transform: scale(1.06);
    filter: drop-shadow(0 20px 40px rgba(15, 23, 42, 0.28));
}

/* 属性部分 */
.attributes-section {
    background: linear-gradient(145deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 16px;
    padding: 14px;
    border: 1px solid rgba(59, 130, 246, 0.12);
    box-shadow: 0 5px 18px rgba(15, 23, 42, 0.08);
}

.section-title {
    font-size: 16px;
    font-weight: 800;
    color: #1e293b;
    margin: 0 0 10px 0;
    letter-spacing: 0.4px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.section-icon {
    width: 24px;
    height: 24px;
    object-fit: contain;
    flex-shrink: 0;
    transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.section-icon:hover {
    transform: scale(1.2);
}

.attribute-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.attribute-tag {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    background: white;
    border-radius: 20px;
    border: 1px solid rgba(15, 23, 42, 0.08);
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.attribute-tag:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
}

.attribute-icon-small {
    width: 20px;
    height: 20px;
    border-radius: 50%;
}

.attribute-name {
    font-size: 12px;
    font-weight: 700;
    color: #1e293b;
    margin: 0;
}

/* 价格信息 */
.price-info {
    display: flex;
    align-items: center;
    gap: 12px;
    background: linear-gradient(135deg, #3b82f6 0%, #2563eb 50%, #1d4ed8 100%);
    padding: 16px 20px;
    border-radius: 16px;
    box-shadow: 0 8px 28px rgba(37, 99, 235, 0.4);
    position: relative;
    overflow: hidden;
    flex-shrink: 0;
}

.price-info::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.35), transparent);
    transition: left 0.85s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.price-info:hover::before {
    left: 100%;
}

.price-icon-img {
    width: 36px;
    height: 36px;
    object-fit: contain;
    position: relative;
    z-index: 1;
    transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.price-icon-img:hover {
    transform: scale(1.18);
}

.price-text-wrapper {
    display: flex;
    flex-direction: column;
    position: relative;
    z-index: 1;
}

.price-label {
    font-size: 12px;
    font-weight: 700;
    color: rgba(219, 234, 254, 0.95);
    margin-bottom: 2px;
    letter-spacing: 0.6px;
}

.price-value-large {
    font-size: 28px;
    font-weight: 900;
    color: white;
    line-height: 1;
    text-shadow: 0 2px 12px rgba(15, 23, 42, 0.2);
}

/* 右侧信息区 */
.pet-info-section {
    flex: 1;
    min-width: 240px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
}

.pet-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;
    flex-wrap: wrap;
}

.pet-name-large {
    font-size: 26px;
    font-weight: 900;
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0;
    letter-spacing: 1px;
}

.pet-name-icon {
    width: 32px;
    height: 32px;
    object-fit: contain;
    transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.pet-name-icon:hover {
    transform: scale(1.18);
}

.group-badge {
    color: white;
    padding: 7px 18px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 0.6px;
    box-shadow: 0 7px 24px rgba(15, 23, 42, 0.25);
    transition: all 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
    white-space: nowrap;
    text-align: center;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.group-badge:hover {
    transform: translateY(-3px) scale(1.05);
    box-shadow: 0 12px 34px rgba(15, 23, 42, 0.35);
}

/* 信息卡片 */
.info-cards {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-bottom: 16px;
}

.info-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    padding: 12px 8px;
    background: linear-gradient(145deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 14px;
    border: 1px solid rgba(59, 130, 246, 0.12);
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.info-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
    border-color: rgba(59, 130, 246, 0.25);
}

.info-label {
    font-size: 13px;
    font-weight: 600;
    color: #94a3b8;
    letter-spacing: 0.4px;
}

.info-value {
    font-size: 16px;
    font-weight: 800;
    color: #1e293b;
}

.stage-value {
    font-weight: 900;
}

.abilities-section,
.description-section {
    margin-bottom: 14px;
}

.abilities-section {
    flex: 1;
    display: flex;
    flex-direction: column;
}

.abilities-content {
    background: linear-gradient(145deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 14px;
    padding: 14px;
    border: 1px solid rgba(15, 23, 42, 0.05);
    flex: 1;
}

.abilities-list {
    list-style: none;
    padding: 0;
    margin: 0;
}

.abilities-list li {
    padding: 8px 0;
    padding-left: 24px;
    position: relative;
    color: #334155;
    font-size: 13px;
    line-height: 1.6;
    border-radius: 10px;
    margin-bottom: 2px;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.abilities-list li:hover {
    background: rgba(59, 130, 246, 0.06);
    padding-left: 28px;
}

.abilities-list li::before {
    content: '\2726';
    position: absolute;
    left: 6px;
    color: #3b82f6;
    font-weight: bold;
    font-size: 12px;
}

.empty-hint {
    font-size: 13px;
    color: #94a3b8;
    font-style: italic;
    margin: 0;
    text-align: center;
    padding: 8px;
}

.description-text {
    font-size: 13px;
    color: #334155;
    line-height: 1.75;
    margin: 0;
    padding: 14px;
    background: linear-gradient(145deg, #f8fafc 0%, #f1f5f9 100%);
    border-radius: 14px;
    border: 1px solid rgba(15, 23, 42, 0.05);
}

/* 页码指示器 */
.page-indicator {
    font-size: 12px;
    font-weight: 700;
    color: #93c5fd;
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.85) 0%, rgba(30, 58, 95, 0.85) 100%);
    padding: 10px 24px;
    border-radius: 20px;
    letter-spacing: 0.5px;
    margin-top: 16px;
    border: 1px solid rgba(96, 165, 250, 0.25);
    backdrop-filter: blur(10px);
}

/* 滑动提示 */
.swipe-hint {
    display: none;
    font-size: 12px;
    font-weight: 600;
    color: #93c5fd;
    margin-top: 10px;
    gap: 8px;
    align-items: center;
}

.swipe-icon {
    font-size: 14px;
    animation: swipePulse 1.5s ease-in-out infinite;
}

@keyframes swipePulse {
    0%, 100% { opacity: 0.5; transform: translateX(0); }
    50% { opacity: 1; transform: translateX(3px); }
}

/* ======== 响应式适配 ======== */

@media (max-width: 768px) {
    .modal-overlay {
        padding: 12px;
        justify-content: flex-start;
        overflow-y: auto;
    }

    .modal-wrapper {
        flex-direction: column;
        max-width: 100%;
        margin-top: auto;
        margin-bottom: auto;
    }

    .modal-container {
        border-radius: 20px;
        order: 1;
    }

    .modal-header {
        padding: 16px 20px;
        border-radius: 20px 20px 0 0;
    }

    .modal-title {
        font-size: 18px;
    }

    .close-button {
        width: 34px;
        height: 34px;
        font-size: 22px;
    }

    .modal-content {
        padding: 16px 18px 20px 18px;
    }

    .pet-detail {
        flex-direction: column;
        gap: 16px;
        height: auto;
    }

    .pet-left-section {
        width: 100%;
        flex-direction: row;
        flex-wrap: wrap;
        gap: 10px;
    }

    .pet-image-box {
        width: 140px;
        height: 140px;
        padding: 12px;
        border-radius: 14px;
        flex-shrink: 0;
        max-height: none;
    }

    .attributes-section {
        flex: 1;
        min-width: 120px;
    }

    .price-info {
        width: 100%;
        padding: 12px 16px;
    }

    .price-value-large {
        font-size: 24px;
    }

    .pet-info-section {
        min-width: auto;
    }

    .pet-header {
        margin-bottom: 12px;
    }

    .pet-name-large {
        font-size: 22px;
    }

    .info-cards {
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        margin-bottom: 12px;
    }

    .info-card {
        padding: 10px 6px;
        border-radius: 12px;
    }

    .info-label {
        font-size: 12px;
    }

    .info-value {
        font-size: 15px;
    }

    .abilities-section,
    .description-section {
        margin-bottom: 12px;
    }

    .section-title {
        font-size: 15px;
        margin-bottom: 8px;
    }

    .section-icon {
        width: 22px;
        height: 22px;
    }

    .abilities-content,
    .description-text {
        padding: 10px;
        border-radius: 12px;
    }

    .abilities-list li {
        font-size: 12px;
        padding: 6px 0 6px 20px;
    }

    .description-text {
        font-size: 12px;
        line-height: 1.65;
    }

    /* 移动端翻页按钮移到下方 */
    .side-nav-button {
        position: fixed;
        top: 50%;
        transform: translateY(-50%);
        width: 40px;
        height: 80px;
        z-index: 1001;
        margin: 0;
    }

    .left-nav {
        left: 4px;
    }

    .right-nav {
        right: 4px;
    }

    .side-nav-button:hover {
        transform: translateY(-50%) scale(1.05);
    }

    .side-nav-arrow {
        font-size: 28px;
    }

    .page-indicator {
        margin-top: 12px;
        padding: 8px 18px;
        font-size: 11px;
    }

    .swipe-hint {
        display: flex;
    }
}

@media (max-width: 480px) {
    .modal-overlay {
        padding: 8px;
    }

    .modal-container {
        border-radius: 16px;
    }

    .modal-header {
        padding: 14px 16px;
        border-radius: 16px 16px 0 0;
    }

    .modal-title {
        font-size: 16px;
    }

    .modal-content {
        padding: 12px 14px 16px 14px;
    }

    .pet-image-box {
        width: 120px;
        height: 120px;
        padding: 10px;
    }

    .pet-name-large {
        font-size: 20px;
    }

    .group-badge {
        padding: 5px 14px;
        font-size: 11px;
    }

    .info-cards {
        gap: 6px;
    }

    .info-card {
        padding: 8px 4px;
        border-radius: 10px;
    }

    .price-info {
        padding: 10px 14px;
    }

    .price-value-large {
        font-size: 22px;
    }

    .side-nav-button {
        width: 36px;
        height: 64px;
        border-radius: 10px;
    }

    .side-nav-arrow {
        font-size: 24px;
    }
}
</style>
