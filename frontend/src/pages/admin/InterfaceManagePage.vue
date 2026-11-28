<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed, nextTick } from 'vue'
import { getSiteConfig, getCachedSiteConfig, updateSiteConfig, replaceHeaderBg, replaceAnnouncementBg, getAnnouncement } from '@/api'
import AppIcon from '@/components/ui/AppIcon.vue'

interface ToastState {
    msg: string
    type: 'success' | 'error'
    visible: boolean
}

const toast = ref<ToastState>({ msg: '', type: 'success', visible: false })
let toastTimer: ReturnType<typeof setTimeout> | null = null

function showToast(msg: string, type: 'success' | 'error' = 'success') {
    toast.value = { msg, type, visible: true }
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => { toast.value.visible = false }, 3000)
}

const HEADER_BG_KEY = 'bg_home'
const ANNOUNCEMENT_BG_KEY = 'bg_announcement_bar'

const cachedConfig = getCachedSiteConfig()
const headerBg = ref(cachedConfig?.[HEADER_BG_KEY] || '')
const announcementBg = ref(cachedConfig?.[ANNOUNCEMENT_BG_KEY] || '')
const announcementText = ref('')
const loading = ref(!cachedConfig)

const uploadingHeader = ref(false)
const uploadingAnnouncement = ref(false)

const headerScale = ref(100)
const headerPosX = ref(50)
const headerPosY = ref(50)

const announcementScale = ref(100)
const announcementPosX = ref(50)
const announcementPosY = ref(50)

// 预览基准尺寸：与前台真实组件保持一致
const HEADER_DESIGN_W = 1400
const HEADER_DESIGN_H = 380
const ANNOUNCEMENT_DESIGN_W = 900
const ANNOUNCEMENT_DESIGN_H = 180

// 与 HomePage 完全相同的百分比定位公式
const headerPreviewWrapperStyle = computed(() => {
    const scale = headerScale.value / 100
    const posX = headerPosX.value
    const posY = headerPosY.value
    return {
        width: `${scale * 100}%`,
        height: `${scale * 100}%`,
        left: `${50 - posX * scale}%`,
        top: `${50 - posY * scale}%`
    }
})

// 与 AnnouncementBar 完全相同的像素定位公式（基准 900x120）
const announcementPreviewWrapperStyle = computed(() => {
    const scale = announcementScale.value / 100
    const posX = announcementPosX.value
    const posY = announcementPosY.value
    const wrapperWidth = 900 * scale
    const wrapperHeight = 120 * scale
    return {
        width: `${wrapperWidth}px`,
        height: `${wrapperHeight}px`,
        left: `calc(50% - ${wrapperWidth * posX / 100}px)`,
        top: `calc(50% - ${wrapperHeight * posY / 100}px)`
    }
})

const headerStageRef = ref<HTMLElement | null>(null)
const announcementStageRef = ref<HTMLElement | null>(null)
const headerPreviewScale = ref(1)
const announcementPreviewScale = ref(1)
let resizeObserver: ResizeObserver | null = null

function updatePreviewScales() {
    if (headerStageRef.value) {
        headerPreviewScale.value = headerStageRef.value.clientWidth / HEADER_DESIGN_W
    }
    if (announcementStageRef.value) {
        announcementPreviewScale.value = announcementStageRef.value.clientWidth / ANNOUNCEMENT_DESIGN_W
    }
}

function loadStyles(config: Record<string, string>) {
    headerScale.value = parseInt(config['bg_home_scale'] || '100')
    headerPosX.value = parseInt(config['bg_home_pos_x'] || '50')
    headerPosY.value = parseInt(config['bg_home_pos_y'] || '50')
    announcementScale.value = parseInt(config['bg_announcement_bar_scale'] || '100')
    announcementPosX.value = parseInt(config['bg_announcement_bar_pos_x'] || '50')
    announcementPosY.value = parseInt(config['bg_announcement_bar_pos_y'] || '50')
}

function updateLocalCache(updates: Record<string, string>) {
    try {
        const raw = localStorage.getItem('site_config_cache')
        const cached = raw ? JSON.parse(raw) : {}
        const merged = { ...cached, ...updates }
        localStorage.setItem('site_config_cache', JSON.stringify(merged))
    } catch {}
}

async function loadConfig() {
    loading.value = true
    try {
        const config = await getSiteConfig()
        headerBg.value = config[HEADER_BG_KEY] || '/images/bg/高举迪莫.jpg'
        announcementBg.value = config[ANNOUNCEMENT_BG_KEY] || '/images/bg/机械方方青色星星.jpg'
        loadStyles(config)
    } catch (err) {
        console.error('加载界面配置失败:', err)
        showToast('加载配置失败', 'error')
    } finally {
        loading.value = false
        await nextTick()
        updatePreviewScales()
    }
}

async function loadAnnouncementPreview() {
    try {
        const data = await getAnnouncement()
        announcementText.value = data?.content || ''
    } catch {
        announcementText.value = ''
    }
}

async function saveHeaderStyle() {
    const updates = {
        'bg_home_scale': String(headerScale.value),
        'bg_home_pos_x': String(headerPosX.value),
        'bg_home_pos_y': String(headerPosY.value)
    }
    try {
        await updateSiteConfig(updates)
        updateLocalCache(updates)
        showToast('Header 样式已保存', 'success')
    } catch (err) {
        showToast('保存失败', 'error')
    }
}

async function saveAnnouncementStyle() {
    const updates = {
        'bg_announcement_bar_scale': String(announcementScale.value),
        'bg_announcement_bar_pos_x': String(announcementPosX.value),
        'bg_announcement_bar_pos_y': String(announcementPosY.value)
    }
    try {
        await updateSiteConfig(updates)
        updateLocalCache(updates)
        showToast('公告栏样式已保存', 'success')
    } catch (err) {
        showToast('保存失败', 'error')
    }
}

function resetHeaderStyle() {
    headerScale.value = 100
    headerPosX.value = 50
    headerPosY.value = 50
}

function resetAnnouncementStyle() {
    announcementScale.value = 100
    announcementPosX.value = 50
    announcementPosY.value = 50
}

async function handleHeaderUpload(e: Event) {
    const input = e.target as HTMLInputElement
    const file = input.files?.[0]
    if (!file) return
    uploadingHeader.value = true
    try {
        const result = await replaceHeaderBg(file)
        headerBg.value = result.url
        showToast('Header 背景已替换成功', 'success')
        await loadConfig()
    } catch (err) {
        console.error('替换失败:', err)
        showToast('替换失败', 'error')
    } finally {
        uploadingHeader.value = false
        input.value = ''
    }
}

async function handleAnnouncementUpload(e: Event) {
    const input = e.target as HTMLInputElement
    const file = input.files?.[0]
    if (!file) return
    uploadingAnnouncement.value = true
    try {
        const result = await replaceAnnouncementBg(file)
        announcementBg.value = result.url
        showToast('公告栏背景已替换成功', 'success')
        await loadConfig()
    } catch (err) {
        console.error('替换失败:', err)
        showToast('替换失败', 'error')
    } finally {
        uploadingAnnouncement.value = false
        input.value = ''
    }
}

onMounted(async () => {
    await loadConfig()
    loadAnnouncementPreview()
    if (typeof ResizeObserver !== 'undefined') {
        resizeObserver = new ResizeObserver(() => updatePreviewScales())
        if (headerStageRef.value) resizeObserver.observe(headerStageRef.value)
        if (announcementStageRef.value) resizeObserver.observe(announcementStageRef.value)
    }
    window.addEventListener('resize', updatePreviewScales)
})

onUnmounted(() => {
    resizeObserver?.disconnect()
    window.removeEventListener('resize', updatePreviewScales)
    if (toastTimer) clearTimeout(toastTimer)
})
</script>

<template>
    <div class="interface-manage-page">
        <div class="page-header">
            <h2 class="page-title">界面管理</h2>
            <p class="page-subtitle">预览区按前台真实结构 1:1 渲染，所见即所得</p>
        </div>

        <div v-if="loading" class="loading-state">
            <div class="loading-spinner"></div>
            <span>加载配置中...</span>
        </div>

        <div v-else class="config-grid">
            <!-- Header 区域 -->
            <div class="config-card">
                <div class="card-header">
                    <span class="card-icon"><AppIcon name="image" :size="18" /></span>
                    <h3 class="card-title">Header 区域背景</h3>
                    <span class="card-tag">首页顶部</span>
                </div>
                <div class="card-body">
                    <div class="section-label">
                        <span>效果预览</span>
                        <span class="section-note">真实渲染</span>
                    </div>

                    <div ref="headerStageRef" class="preview-stage" :style="{ aspectRatio: `${HEADER_DESIGN_W} / ${HEADER_DESIGN_H}` }">
                        <div
                            class="preview-canvas"
                            :style="{
                                width: HEADER_DESIGN_W + 'px',
                                height: HEADER_DESIGN_H + 'px',
                                transform: `scale(${headerPreviewScale})`
                            }"
                        >
                            <!-- 与 HomePage 中 .app-header 一致 -->
                            <div class="pv-header">
                                <div class="pv-header-bg" :style="headerPreviewWrapperStyle">
                                    <img v-if="headerBg" :src="headerBg" alt="Header 背景预览" />
                                </div>
                                <div class="pv-header-mask"></div>
                                <div class="pv-header-content">
                                    <img class="pv-header-ball" :src="'/images/balls/棱镜球.png'" alt="棱镜球" />
                                    <h1 class="pv-header-title">
                                        <span v-for="(ch, i) in '笑笑&屁屁-洛克王国世界'" :key="i">{{ ch }}</span>
                                    </h1>
                                    <p class="pv-header-sub">精灵图鉴</p>
                                </div>
                                <div class="pv-header-chip">HEADER</div>
                            </div>
                        </div>
                    </div>

                    <div class="control-list">
                        <div class="control-item">
                            <label>缩放比例 <span class="control-value">{{ headerScale }}%</span></label>
                            <input type="range" min="100" max="1000" v-model.number="headerScale" class="control-slider" />
                            <div class="control-hint">100% <span class="hint-center">原始</span> 1000%</div>
                        </div>
                        <div class="control-item">
                            <label>水平位置 <span class="control-value">{{ headerPosX }}%</span></label>
                            <input type="range" min="0" max="100" v-model.number="headerPosX" class="control-slider" />
                            <div class="control-hint">左 <span class="hint-center">居中</span> 右</div>
                        </div>
                        <div class="control-item">
                            <label>垂直位置 <span class="control-value">{{ headerPosY }}%</span></label>
                            <input type="range" min="0" max="100" v-model.number="headerPosY" class="control-slider" />
                            <div class="control-hint">上 <span class="hint-center">居中</span> 下</div>
                        </div>
                    </div>

                    <div class="action-row">
                        <button class="btn-save" @click="saveHeaderStyle">
                            <AppIcon name="save" :size="15" /> 保存样式
                        </button>
                        <button class="btn-reset" @click="resetHeaderStyle">
                            <AppIcon name="reset" :size="15" /> 重置默认
                        </button>
                    </div>

                    <div class="divider"></div>

                    <div class="section-label"><span>资源替换</span></div>
                    <div class="upload-row">
                        <label class="upload-btn" :class="{ uploading: uploadingHeader }">
                            <input type="file" accept="image/*" @change="handleHeaderUpload" />
                            <AppIcon name="upload" :size="15" />
                            <span>{{ uploadingHeader ? '替换中...' : '上传替换背景图' }}</span>
                        </label>
                    </div>
                    <p class="desc-text">上传新图片将直接覆盖原文件，前台自动生效</p>
                </div>
            </div>

            <!-- 公告栏 -->
            <div class="config-card">
                <div class="card-header">
                    <span class="card-icon"><AppIcon name="megaphone" :size="18" /></span>
                    <h3 class="card-title">公告栏背景</h3>
                    <span class="card-tag">首页公告</span>
                </div>
                <div class="card-body">
                    <div class="section-label">
                        <span>效果预览</span>
                        <span class="section-note">真实渲染</span>
                    </div>

                    <div ref="announcementStageRef" class="preview-stage" :style="{ aspectRatio: `${ANNOUNCEMENT_DESIGN_W} / ${ANNOUNCEMENT_DESIGN_H}` }">
                        <div
                            class="preview-canvas"
                            :style="{
                                width: ANNOUNCEMENT_DESIGN_W + 'px',
                                height: ANNOUNCEMENT_DESIGN_H + 'px',
                                transform: `scale(${announcementPreviewScale})`
                            }"
                        >
                            <!-- 与 AnnouncementBar 一致的结构 -->
                            <div class="pv-ann">
                                <div class="pv-ann-bg">
                                    <div v-if="announcementBg" class="pv-ann-bg-inner" :style="announcementPreviewWrapperStyle">
                                        <img :src="announcementBg" alt="公告栏背景预览" />
                                    </div>
                                    <div class="pv-ann-overlay"></div>
                                </div>
                                <div class="pv-ann-grid"></div>
                                <span class="pv-corner tl"></span>
                                <span class="pv-corner tr"></span>
                                <span class="pv-corner bl"></span>
                                <span class="pv-corner br"></span>
                                <div class="pv-ann-header">
                                    <div class="pv-ann-icon">
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                            <rect x="3" y="3" width="18" height="18" rx="3" />
                                            <path d="M9 9h6v6H9z" />
                                            <path d="M12 3v3M12 18v3M3 12h3M18 12h3" />
                                        </svg>
                                    </div>
                                    <span class="pv-ann-label">系统公告</span>
                                    <span class="pv-ann-badge">LIVE</span>
                                    <span class="pv-ann-dot"></span>
                                </div>
                                <div class="pv-ann-body">
                                    <div class="pv-ann-text">{{ announcementText || '这里会显示前台公告栏的真实文字内容，样式与背景完全一致。' }}</div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="control-list">
                        <div class="control-item">
                            <label>缩放比例 <span class="control-value">{{ announcementScale }}%</span></label>
                            <input type="range" min="100" max="1000" v-model.number="announcementScale" class="control-slider" />
                            <div class="control-hint">100% <span class="hint-center">原始</span> 1000%</div>
                        </div>
                        <div class="control-item">
                            <label>水平位置 <span class="control-value">{{ announcementPosX }}%</span></label>
                            <input type="range" min="0" max="100" v-model.number="announcementPosX" class="control-slider" />
                            <div class="control-hint">左 <span class="hint-center">居中</span> 右</div>
                        </div>
                        <div class="control-item">
                            <label>垂直位置 <span class="control-value">{{ announcementPosY }}%</span></label>
                            <input type="range" min="0" max="100" v-model.number="announcementPosY" class="control-slider" />
                            <div class="control-hint">上 <span class="hint-center">居中</span> 下</div>
                        </div>
                    </div>

                    <div class="action-row">
                        <button class="btn-save" @click="saveAnnouncementStyle">
                            <AppIcon name="save" :size="15" /> 保存样式
                        </button>
                        <button class="btn-reset" @click="resetAnnouncementStyle">
                            <AppIcon name="reset" :size="15" /> 重置默认
                        </button>
                    </div>

                    <div class="divider"></div>

                    <div class="section-label"><span>资源替换</span></div>
                    <div class="upload-row">
                        <label class="upload-btn" :class="{ uploading: uploadingAnnouncement }">
                            <input type="file" accept="image/*" @change="handleAnnouncementUpload" />
                            <AppIcon name="upload" :size="15" />
                            <span>{{ uploadingAnnouncement ? '替换中...' : '上传替换背景图' }}</span>
                        </label>
                    </div>
                    <p class="desc-text">上传新图片将直接覆盖原文件，前台自动生效</p>
                </div>
            </div>
        </div>

        <Transition name="toast">
            <div v-if="toast.visible" class="toast-bar" :class="toast.type">
                <span class="toast-icon">
                    <AppIcon :name="toast.type === 'success' ? 'check' : 'x'" :size="16" />
                </span>
                <span>{{ toast.msg }}</span>
            </div>
        </Transition>
    </div>
</template>

<style scoped>
.interface-manage-page {
    max-width: 1160px;
    margin: 0 auto;
    position: relative;
    min-height: 100%;
    padding: 4px 4px 40px;
}

.interface-manage-page::before {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: url('/images/bg/喵呜小草.png') center center / cover no-repeat;
    opacity: 0.12;
    pointer-events: none;
    z-index: -1;
}

.page-header {
    margin-bottom: 22px;
}

.page-title {
    font-size: 24px;
    font-weight: 800;
    color: #0f172a;
    margin: 0;
    letter-spacing: 1px;
}

.page-subtitle {
    margin: 6px 0 0;
    font-size: 13px;
    color: #64748b;
}

.loading-state {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 40px;
    color: #64748b;
    font-size: 14px;
}

.loading-spinner {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    border: 3px solid rgba(148, 163, 184, 0.2);
    border-top-color: #38bdf8;
    animation: spin 0.8s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

.config-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
    gap: 20px;
}

.config-card {
    background: linear-gradient(160deg, #ffffff 0%, #f5faff 100%);
    border: 1px solid rgba(59, 130, 246, 0.18);
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 12px 30px rgba(30, 64, 175, 0.1);
}

.card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 14px 18px;
    border-bottom: 1px solid rgba(59, 130, 246, 0.14);
    background: rgba(239, 246, 255, 0.85);
}

.card-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    border-radius: 9px;
    color: #0284c7;
    background: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.28);
}

.card-title {
    margin: 0;
    font-size: 15px;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: 0.5px;
}

.card-tag {
    margin-left: auto;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #475569;
    background: rgba(148, 163, 184, 0.16);
    border: 1px solid rgba(148, 163, 184, 0.24);
}

.card-body {
    padding: 16px 18px 18px;
}

.section-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #475569;
    margin-bottom: 10px;
}

.section-note {
    font-size: 10px;
    font-weight: 700;
    color: #0369a1;
    padding: 2px 7px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.3);
    letter-spacing: 0.5px;
}

/* 预览舞台：内部按真实宽度渲染后整体缩放 */
.preview-stage {
    position: relative;
    width: 100%;
    overflow: hidden;
    border-radius: 12px;
    background: #e9f2ff;
    border: 1px solid rgba(59, 130, 246, 0.18);
    margin-bottom: 16px;
}

.preview-canvas {
    position: absolute;
    top: 0;
    left: 0;
    transform-origin: top left;
    pointer-events: none;
}

/* ===== Header 预览（复刻 .app-header） ===== */
.pv-header {
    position: relative;
    width: 100%;
    height: 100%;
    border-radius: 20px;
    border: 2px solid rgba(96, 165, 250, 0.25);
    box-shadow: 0 12px 48px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(255, 255, 255, 0.06) inset;
    overflow: hidden;
    background: linear-gradient(180deg, #0a0f25 0%, #1e293b 50%, #0f172a 100%);
    display: flex;
    align-items: center;
    justify-content: center;
}

.pv-header-bg {
    position: absolute;
    top: 0;
    overflow: hidden;
    z-index: 0;
}

.pv-header-bg img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

.pv-header-mask {
    position: absolute;
    inset: 0;
    background: rgba(0, 0, 0, 0.4);
    z-index: 1;
}

.pv-header-content {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
}

.pv-header-ball {
    width: 72px;
    height: 72px;
    object-fit: contain;
    margin-bottom: 8px;
    filter: drop-shadow(0 10px 20px rgba(2, 8, 20, 0.4));
}

.pv-header-title {
    display: flex;
    justify-content: center;
    align-items: center;
    flex-wrap: wrap;
    margin: 0;
    font-family: 'Ma Shan Zheng', 'ZCOOL KuaiLe', 'Noto Serif SC', cursive, sans-serif;
    font-size: 68px;
    font-weight: 700;
    letter-spacing: 4px;
    line-height: 1.2;
    color: #fff;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.45);
}

.pv-header-sub {
    margin: 0;
    font-size: 20px;
    letter-spacing: 6px;
    color: rgba(226, 232, 240, 0.85);
}

.pv-header-chip {
    position: absolute;
    top: 14px;
    left: 16px;
    z-index: 3;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    color: rgba(186, 230, 253, 0.8);
    background: rgba(8, 20, 40, 0.55);
    border: 1px solid rgba(125, 211, 252, 0.25);
}

/* ===== 公告栏预览（复刻 .announcement-bar） ===== */
.pv-ann {
    position: relative;
    width: 900px;
    height: 180px;
    margin: 0 auto;
    padding: 24px 28px;
    border-radius: 14px;
    overflow: hidden;
    border: 1px solid rgba(6, 182, 212, 0.3);
    box-shadow: 0 4px 24px rgba(6, 182, 212, 0.12), inset 0 1px 0 rgba(6, 182, 212, 0.1);
    background: #081e32;
    box-sizing: border-box;
}

.pv-ann-bg {
    position: absolute;
    inset: 0;
    overflow: hidden;
    z-index: 0;
}

.pv-ann-bg-inner {
    position: absolute;
}

.pv-ann-bg-inner img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    display: block;
}

.pv-ann-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(135deg,
        rgba(8, 30, 50, 0.85) 0%,
        rgba(8, 145, 178, 0.25) 50%,
        rgba(8, 30, 50, 0.85) 100%);
    z-index: 1;
}

.pv-ann-grid {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(rgba(6, 182, 212, 0.06) 1px, transparent 1px),
        linear-gradient(90deg, rgba(6, 182, 212, 0.06) 1px, transparent 1px);
    background-size: 24px 24px;
    z-index: 1;
}

.pv-corner {
    position: absolute;
    width: 16px;
    height: 16px;
    border-color: rgba(6, 182, 212, 0.4);
    z-index: 2;
}

.pv-corner.tl { top: 6px; left: 6px; border-top: 2px solid; border-left: 2px solid; }
.pv-corner.tr { top: 6px; right: 6px; border-top: 2px solid; border-right: 2px solid; }
.pv-corner.bl { bottom: 6px; left: 6px; border-bottom: 2px solid; border-left: 2px solid; }
.pv-corner.br { bottom: 6px; right: 6px; border-bottom: 2px solid; border-right: 2px solid; }

.pv-ann-header {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    gap: 12px;
}

.pv-ann-icon {
    width: 38px;
    height: 38px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 10px;
    background: rgba(6, 182, 212, 0.15);
    border: 1px solid rgba(6, 182, 212, 0.3);
    color: #22d3ee;
}

.pv-ann-icon svg {
    width: 20px;
    height: 20px;
}

.pv-ann-label {
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #22d3ee;
    text-transform: uppercase;
}

.pv-ann-badge {
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #0c4a6e;
    padding: 2px 8px;
    border-radius: 4px;
    background: #22d3ee;
}

.pv-ann-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #22d3ee;
    box-shadow: 0 0 8px #06b6d4, 0 0 16px #0891b2;
}

.pv-ann-body {
    position: relative;
    z-index: 2;
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid rgba(6, 182, 212, 0.15);
}

.pv-ann-text {
    font-size: 15px;
    line-height: 1.8;
    color: rgba(226, 232, 240, 0.92);
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.3);
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    overflow: hidden;
    word-break: break-word;
}

/* 控件 */
.control-list {
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.control-item label {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;
    font-weight: 600;
    color: #475569;
    margin-bottom: 6px;
}

.control-value {
    font-weight: 800;
    color: #0284c7;
    font-variant-numeric: tabular-nums;
}

.control-slider {
    width: 100%;
    height: 4px;
    border-radius: 999px;
    appearance: none;
    -webkit-appearance: none;
    background: linear-gradient(90deg, rgba(56, 189, 248, 0.55), rgba(59, 130, 246, 0.25));
    outline: none;
    cursor: pointer;
}

.control-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #e0f2fe;
    border: 2px solid #38bdf8;
    box-shadow: 0 2px 8px rgba(56, 189, 248, 0.5);
    cursor: pointer;
}

.control-slider::-moz-range-thumb {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #e0f2fe;
    border: 2px solid #38bdf8;
    cursor: pointer;
}

.control-hint {
    display: flex;
    justify-content: space-between;
    font-size: 10px;
    color: #94a3b8;
    margin-top: 4px;
}

.hint-center {
    color: #b6c2d2;
}

.action-row {
    display: flex;
    gap: 10px;
    margin-top: 16px;
}

.btn-save,
.btn-reset,
.upload-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 16px;
    border-radius: 9px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s ease;
}

.btn-save {
    border: 1px solid rgba(56, 189, 248, 0.4);
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.9) 0%, rgba(37, 99, 235, 0.9) 100%);
    color: #f0f9ff;
    box-shadow: 0 6px 16px rgba(14, 165, 233, 0.24);
}

.btn-save:hover {
    transform: translateY(-1px);
    box-shadow: 0 10px 22px rgba(14, 165, 233, 0.35);
}

.btn-reset {
    border: 1px solid rgba(148, 163, 184, 0.4);
    background: rgba(241, 245, 249, 0.9);
    color: #475569;
}

.btn-reset:hover {
    border-color: rgba(148, 163, 184, 0.7);
    background: #f1f5f9;
}

.divider {
    height: 1px;
    margin: 18px 0 16px;
    background: linear-gradient(90deg, transparent, rgba(59, 130, 246, 0.28), transparent);
}

.upload-btn {
    border: 1px dashed rgba(59, 130, 246, 0.45);
    background: rgba(239, 246, 255, 0.85);
    color: #1e40af;
}

.upload-btn:hover {
    border-color: rgba(14, 165, 233, 0.7);
    color: #0369a1;
    background: #e0f2fe;
}

.upload-btn.uploading {
    opacity: 0.6;
    pointer-events: none;
}

.upload-btn input[type="file"] {
    display: none;
}

.desc-text {
    margin: 10px 0 0;
    font-size: 11px;
    color: #94a3b8;
    line-height: 1.6;
}

/* Toast */
.toast-bar {
    position: fixed;
    top: 24px;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 18px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    color: #f8fafc;
    background: rgba(15, 23, 42, 0.95);
    border: 1px solid rgba(96, 165, 250, 0.3);
    box-shadow: 0 12px 32px rgba(2, 8, 20, 0.5);
    z-index: 50;
}

.toast-bar.success { border-color: rgba(52, 211, 153, 0.5); }
.toast-bar.error { border-color: rgba(248, 113, 113, 0.5); }

.toast-icon {
    display: inline-flex;
    align-items: center;
    color: #34d399;
}

.toast-bar.error .toast-icon {
    color: #f87171;
}

.toast-enter-active,
.toast-leave-active {
    transition: all 0.25s ease;
}

.toast-enter-from,
.toast-leave-to {
    opacity: 0;
    transform: translate(-50%, -12px);
}

/* 响应式 */
@media (max-width: 1100px) {
    .config-grid {
        grid-template-columns: 1fr;
    }
}

@media (max-width: 768px) {
    .interface-manage-page {
        padding: 0 10px 28px;
    }

    .interface-manage-page::before {
        left: 0;
    }

    .page-title {
        font-size: 20px;
    }

    .page-subtitle {
        font-size: 12px;
    }

    .card-header {
        padding: 12px 14px;
    }

    .card-body {
        padding: 12px 14px 14px;
    }

    .control-item label {
        font-size: 11px;
    }

    .action-row {
        flex-wrap: wrap;
    }

    .btn-save,
    .btn-reset {
        flex: 1;
        justify-content: center;
    }

    .toast-bar {
        width: calc(100% - 32px);
        justify-content: center;
    }
}
</style>
