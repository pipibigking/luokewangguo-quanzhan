<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { getAnnouncement, getSiteConfig, getCachedSiteConfig } from '@/api'
import type { Announcement } from '@/types'
import AppIcon from '@/components/ui/AppIcon.vue'

const announcement = ref<Announcement | null>(null)
const expanded = ref(false)
const cachedConfig = getCachedSiteConfig()
const bgImage = ref(cachedConfig?.['bg_announcement_bar'] || '')
const bgPosX = ref(parseInt(cachedConfig?.['bg_announcement_bar_pos_x'] || '50'))
const bgPosY = ref(parseInt(cachedConfig?.['bg_announcement_bar_pos_y'] || '50'))

const content = computed(() => announcement.value?.content || '')
const marqueeText = computed(() => content.value.replace(/\s*\n+\s*/g, '   ·   '))
const marqueeDuration = computed(() => `${Math.min(60, Math.max(14, marqueeText.value.length * 0.6))}s`)
const isLongText = computed(() => marqueeText.value.length > 46)

function toggleExpand() {
    expanded.value = !expanded.value
}

const barBgStyle = computed(() => ({
    backgroundImage: bgImage.value ? `url(${bgImage.value})` : 'none',
    backgroundPosition: `${bgPosX.value}% ${bgPosY.value}%`
}))

onMounted(async () => {
    try {
        const data = await getAnnouncement()
        if (data && data.content) announcement.value = data
    } catch (err) {
        console.error('加载公告失败:', err)
    }
    try {
        const config = await getSiteConfig()
        bgImage.value = config['bg_announcement_bar'] || ''
        bgPosX.value = parseInt(config['bg_announcement_bar_pos_x'] || '50')
        bgPosY.value = parseInt(config['bg_announcement_bar_pos_y'] || '50')
    } catch (err) {
        console.error('加载公告栏背景配置失败:', err)
    }
})
</script>

<template>
    <div v-if="announcement" class="notice-bar" :class="{ 'is-expanded': expanded }">
        <div class="notice-bg" :style="barBgStyle"></div>

        <span class="notice-tag">
            <AppIcon name="bell" :size="12" />
            公告
        </span>

        <!-- 收起：单行跑马灯，长文本自动滚动 -->
        <div v-if="!expanded" class="notice-marquee" @click="toggleExpand">
            <div
                class="marquee-track"
                :class="{ 'is-scrolling': isLongText }"
                :style="{ animationDuration: marqueeDuration }"
            >
                <span class="marquee-item">{{ marqueeText }}</span>
                <span v-if="isLongText" class="marquee-item" aria-hidden="true">{{ marqueeText }}</span>
            </div>
        </div>

        <!-- 展开：公告条自身变高，文字完整展示 -->
        <div v-else class="notice-expanded">
            <p class="expanded-text">{{ content }}</p>
        </div>

        <button class="notice-toggle" @click="toggleExpand">
            <span class="toggle-label">{{ expanded ? '收起' : '查看全文' }}</span>
            <AppIcon :name="expanded ? 'chevron-up' : 'chevron-down'" :size="12" />
        </button>
    </div>
</template>

<style scoped>
.notice-bar {
    position: relative;
    display: flex;
    align-items: center;
    gap: 9px;
    height: 34px;
    padding: 0 10px;
    border-radius: 10px;
    background: rgba(10, 26, 45, 0.55);
    border: 1px solid rgba(56, 189, 248, 0.22);
    box-shadow: 0 6px 18px -14px rgba(6, 182, 212, 0.7);
    backdrop-filter: blur(10px);
    transition: border-color 0.25s ease, background 0.25s ease;
}

.notice-bar:hover {
    border-color: rgba(56, 189, 248, 0.45);
    background: rgba(10, 26, 45, 0.68);
}

.notice-bar.is-expanded {
    z-index: 30;
    align-items: flex-start;
    height: auto;
    padding: 8px 10px;
    background: rgba(9, 22, 38, 0.82);
    border-color: rgba(56, 189, 248, 0.35);
}

.notice-bar.is-expanded .notice-tag,
.notice-bar.is-expanded .notice-toggle {
    margin-top: 2px;
}

.notice-bg {
    position: absolute;
    inset: 0;
    border-radius: inherit;
    background-size: cover;
    background-repeat: no-repeat;
    opacity: 0.2;
    pointer-events: none;
}

.notice-tag {
    position: relative;
    z-index: 1;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    flex-shrink: 0;
    height: 20px;
    padding: 0 7px;
    border-radius: 6px;
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.92), rgba(14, 165, 233, 0.92));
    color: #ffffff;
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 0.4px;
    white-space: nowrap;
}

/* 跑马灯 */
.notice-marquee {
    position: relative;
    z-index: 1;
    flex: 1;
    min-width: 0;
    overflow: hidden;
    cursor: pointer;
    -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 12px, #000 calc(100% - 12px), transparent 100%);
    mask-image: linear-gradient(90deg, transparent 0, #000 12px, #000 calc(100% - 12px), transparent 100%);
}

.marquee-track {
    display: flex;
    align-items: center;
    white-space: nowrap;
    width: max-content;
    will-change: transform;
}

.marquee-track.is-scrolling {
    animation-name: marquee;
    animation-timing-function: linear;
    animation-iteration-count: infinite;
}

.notice-bar:hover .marquee-track.is-scrolling {
    animation-play-state: paused;
}

.marquee-item {
    padding-right: 48px;
    font-size: 12.5px;
    line-height: 1;
    color: rgba(226, 245, 255, 0.92);
    letter-spacing: 0.2px;
}

@keyframes marquee {
    from {
        transform: translateX(0);
    }
    to {
        transform: translateX(-50%);
    }
}

.notice-toggle {
    position: relative;
    z-index: 1;
    display: inline-flex;
    align-items: center;
    gap: 2px;
    flex-shrink: 0;
    height: 20px;
    padding: 0 7px;
    border-radius: 6px;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background: rgba(255, 255, 255, 0.07);
    color: #bcd9ec;
    font-size: 10.5px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s ease;
    white-space: nowrap;
}

.notice-toggle:hover {
    background: rgba(56, 189, 248, 0.2);
    border-color: rgba(56, 189, 248, 0.5);
    color: #ffffff;
}

/* 展开内容：公告条原地长高 */
.notice-expanded {
    position: relative;
    z-index: 1;
    flex: 1;
    min-width: 0;
    max-height: 180px;
    overflow-y: auto;
    padding-right: 2px;
}

.notice-expanded::-webkit-scrollbar {
    width: 6px;
}

.notice-expanded::-webkit-scrollbar-thumb {
    background: rgba(148, 163, 184, 0.4);
    border-radius: 3px;
}

.expanded-text {
    margin: 0;
    font-size: 12.5px;
    line-height: 1.85;
    color: rgba(226, 245, 255, 0.94);
    white-space: pre-wrap;
    word-break: break-word;
}

@media (max-width: 768px) {
    .notice-bar {
        height: 32px;
        padding: 0 8px;
        gap: 7px;
        border-radius: 9px;
    }

    .marquee-item {
        font-size: 12px;
    }

    .toggle-label {
        display: none;
    }

    .notice-toggle {
        padding: 0 5px;
    }

    .notice-expanded {
        max-height: 140px;
    }
}
</style>
