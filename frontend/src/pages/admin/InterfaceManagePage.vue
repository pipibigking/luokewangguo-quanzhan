<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { getSiteConfig, getCachedSiteConfig, updateSiteConfig, replaceHeaderBg, replaceAnnouncementBg } from '@/api'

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
const loading = ref(!cachedConfig)

const uploadingHeader = ref(false)
const uploadingAnnouncement = ref(false)

const headerScale = ref(100)
const headerPosX = ref(50)
const headerPosY = ref(50)

const announcementScale = ref(100)
const announcementPosX = ref(50)
const announcementPosY = ref(50)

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

const announcementPreviewWrapperStyle = computed(() => {
    const scale = announcementScale.value / 100
    const posX = announcementPosX.value
    const posY = announcementPosY.value
    return {
        width: `${scale * 100}%`,
        height: `${scale * 100}%`,
        left: `${50 - posX * scale}%`,
        top: `${50 - posY * scale}%`
    }
})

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

onMounted(() => {
    loadConfig()
})
</script>

<template>
    <div class="interface-manage-page">
        <div class="page-header">
            <h2 class="page-title">界面管理</h2>
        </div>

        <div v-if="loading" class="loading-state">
            <div class="loading-spinner"></div>
            <span>加载配置中...</span>
        </div>

        <div v-else class="config-grid">
            <div class="config-card">
                <div class="card-header">
                    <span class="card-icon">🖼️</span>
                    <h3 class="card-title">Header 区域背景</h3>
                </div>
                <div class="card-body">
                    <div class="effect-section">
                        <div class="section-label">效果预览</div>
                        <div class="mockup-box mockup-header">
                            <div v-if="headerBg" class="mockup-wrapper" :style="headerPreviewWrapperStyle">
                                <img :src="headerBg" class="mockup-img" />
                            </div>
                            <div v-else class="mockup-placeholder">暂无图片</div>
                            <div class="crosshair" :style="{ left: headerPosX + '%', top: headerPosY + '%' }"></div>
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
                            <button class="btn-save" @click="saveHeaderStyle">💾 保存样式</button>
                            <button class="btn-reset" @click="resetHeaderStyle">↺ 重置默认</button>
                        </div>
                    </div>

                    <div class="divider"></div>

                    <div class="upload-section">
                        <div class="section-label">资源替换</div>
                        <div class="upload-row">
                            <label class="upload-btn" :class="{ uploading: uploadingHeader }">
                                <input type="file" accept="image/*" @change="handleHeaderUpload" />
                                <span v-if="uploadingHeader">替换中...</span>
                                <span v-else>📁 上传替换背景图</span>
                            </label>
                        </div>
                        <p class="desc-text">上传新图片将直接覆盖原文件，前台自动生效</p>
                    </div>
                </div>
            </div>

            <div class="config-card">
                <div class="card-header">
                    <span class="card-icon">📢</span>
                    <h3 class="card-title">公告栏背景</h3>
                </div>
                <div class="card-body">
                    <div class="effect-section">
                        <div class="section-label">效果预览</div>
                        <div class="mockup-box mockup-announcement">
                            <div v-if="announcementBg" class="mockup-wrapper" :style="announcementPreviewWrapperStyle">
                                <img :src="announcementBg" class="mockup-img" />
                            </div>
                            <div v-else class="mockup-placeholder">暂无图片</div>
                            <div class="crosshair" :style="{ left: announcementPosX + '%', top: announcementPosY + '%' }"></div>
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
                            <button class="btn-save" @click="saveAnnouncementStyle">💾 保存样式</button>
                            <button class="btn-reset" @click="resetAnnouncementStyle">↺ 重置默认</button>
                        </div>
                    </div>

                    <div class="divider"></div>

                    <div class="upload-section">
                        <div class="section-label">资源替换</div>
                        <div class="upload-row">
                            <label class="upload-btn" :class="{ uploading: uploadingAnnouncement }">
                                <input type="file" accept="image/*" @change="handleAnnouncementUpload" />
                                <span v-if="uploadingAnnouncement">替换中...</span>
                                <span v-else>📁 上传替换背景图</span>
                            </label>
                        </div>
                        <p class="desc-text">上传新图片将直接覆盖原文件，前台自动生效</p>
                    </div>
                </div>
            </div>
        </div>

        <Transition name="toast">
            <div v-if="toast.visible" class="toast-bar" :class="toast.type">
                <span class="toast-icon">{{ toast.type === 'success' ? '✅' : '❌' }}</span>
                <span>{{ toast.msg }}</span>
            </div>
        </Transition>
    </div>
</template>

<style scoped>
.interface-manage-page {
    max-width: 1100px;
    margin: 0 auto;
    position: relative;
    min-height: 100%;
}

.interface-manage-page::before {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: url('/images/bg/喵呜小草.png') center center / cover no-repeat;
    z-index: -2;
}

.interface-manage-page::after {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: rgba(241, 245, 249, 0.5);
    z-index: -1;
}

.page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
    padding-bottom: 16px;
    border-bottom: 2px solid rgba(6, 182, 212, 0.15);
}

.page-title {
    font-size: 24px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: 1px;
    margin: 0;
}

.loading-state {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 64px 0;
    justify-content: center;
    color: #64748b;
    font-size: 15px;
}

.loading-spinner {
    width: 32px;
    height: 32px;
    border: 3px solid rgba(16, 185, 129, 0.15);
    border-top-color: #10b981;
    border-right-color: #059669;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

.config-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(380px, 1fr));
    gap: 24px;
}

.config-card {
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.65) 0%, rgba(248, 250, 252, 0.6) 100%);
    border-radius: 20px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.6);
    border: 2px solid rgba(16, 185, 129, 0.12);
    overflow: hidden;
    backdrop-filter: blur(6px);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.config-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 32px rgba(15, 23, 42, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.6);
}

.card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 16px 20px;
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.12) 0%, rgba(5, 150, 105, 0.08) 100%);
    border-bottom: 1px solid rgba(16, 185, 129, 0.08);
}

.card-icon {
    font-size: 20px;
}

.card-title {
    font-size: 16px;
    font-weight: 800;
    color: #1e293b;
    margin: 0;
    letter-spacing: 0.5px;
}

.card-body {
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.effect-section {
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.section-label {
    font-size: 13px;
    font-weight: 700;
    color: #475569;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

.mockup-box {
    position: relative;
    width: 100%;
    border-radius: 12px;
    overflow: hidden;
    background: #e2e8f0;
    border: 2px solid #cbd5e1;
    display: flex;
    align-items: center;
    justify-content: center;
}

.mockup-header {
    aspect-ratio: 16 / 4;
}

.mockup-announcement {
    aspect-ratio: 16 / 2.5;
}

.mockup-wrapper {
    position: absolute;
}

.mockup-img {
    width: 100%;
    height: 100%;
    object-fit: contain;
}

.mockup-placeholder {
    font-size: 14px;
    color: #94a3b8;
    font-weight: 500;
}

.crosshair {
    position: absolute;
    width: 20px;
    height: 20px;
    transform: translate(-50%, -50%);
    pointer-events: none;
    z-index: 2;
}

.crosshair::before,
.crosshair::after {
    content: '';
    position: absolute;
    background: rgba(255, 255, 255, 0.95);
    box-shadow: 0 0 0 2px rgba(0, 0, 0, 0.3), 0 0 6px rgba(0, 0, 0, 0.4);
}

.crosshair::before {
    width: 1px;
    height: 100%;
    left: 50%;
    top: 0;
}

.crosshair::after {
    width: 100%;
    height: 1px;
    top: 50%;
    left: 0;
}

.control-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.control-item {
    display: flex;
    flex-direction: column;
    gap: 6px;
}

.control-item label {
    font-size: 13px;
    font-weight: 600;
    color: #334155;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.control-value {
    font-size: 12px;
    font-weight: 700;
    color: #059669;
    background: rgba(16, 185, 129, 0.1);
    padding: 2px 10px;
    border-radius: 6px;
    min-width: 48px;
    text-align: center;
}

.control-slider {
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 6px;
    border-radius: 3px;
    background: #e2e8f0;
    outline: none;
    cursor: pointer;
}

.control-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: #10b981;
    cursor: pointer;
    border: 2px solid #fff;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.control-slider::-webkit-slider-thumb:hover {
    transform: scale(1.15);
    box-shadow: 0 3px 10px rgba(16, 185, 129, 0.4);
}

.control-slider::-moz-range-thumb {
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: #10b981;
    cursor: pointer;
    border: 2px solid #fff;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}

.control-hint {
    font-size: 11px;
    color: #94a3b8;
    display: flex;
    justify-content: space-between;
    padding: 0 2px;
}

.hint-center {
    font-weight: 600;
    color: #64748b;
}

.action-row {
    display: flex;
    gap: 10px;
    margin-top: 4px;
}

.btn-save {
    flex: 1;
    padding: 10px 16px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    border: none;
    cursor: pointer;
    transition: all 0.2s ease;
    box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
}

.btn-save:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(16, 185, 129, 0.4);
}

.btn-save:active {
    transform: scale(0.98);
}

.btn-reset {
    padding: 10px 16px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    color: #64748b;
    background: #f1f5f9;
    border: 1.5px solid #cbd5e1;
    cursor: pointer;
    transition: all 0.2s ease;
}

.btn-reset:hover {
    background: #e2e8f0;
    border-color: #94a3b8;
    color: #475569;
}

.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent 0%, rgba(16, 185, 129, 0.2) 50%, transparent 100%);
    margin: 4px 0;
}

.upload-section {
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.upload-row {
    display: flex;
    justify-content: center;
}

.upload-btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 20px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    color: #475569;
    background: #f8fafc;
    border: 2px dashed #cbd5e1;
    cursor: pointer;
    transition: all 0.2s ease;
}

.upload-btn:hover {
    border-color: #10b981;
    color: #10b981;
    background: rgba(16, 185, 129, 0.04);
}

.upload-btn.uploading {
    opacity: 0.6;
    cursor: not-allowed;
    pointer-events: none;
}

.upload-btn input[type="file"] {
    display: none;
}

.desc-text {
    margin: 0;
    font-size: 12px;
    color: #94a3b8;
    text-align: center;
}

.toast-bar {
    position: fixed;
    top: 32px;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 14px 32px;
    border-radius: 12px;
    font-size: 15px;
    font-weight: 600;
    color: #ffffff;
    box-shadow: 0 8px 32px rgba(15, 23, 42, 0.3);
    z-index: 9999;
    pointer-events: none;
    white-space: nowrap;
}

.toast-bar.success {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.toast-bar.error {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
}

.toast-icon {
    font-size: 18px;
}

.toast-enter-active {
    transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.toast-leave-active {
    transition: all 0.3s ease-in;
}

.toast-enter-from {
    opacity: 0;
    transform: translateX(-50%) translateY(-24px) scale(0.85);
}

.toast-leave-to {
    opacity: 0;
    transform: translateX(-50%) translateY(-16px) scale(0.9);
}

@media (max-width: 768px) {
    .config-grid {
        grid-template-columns: 1fr;
    }

    .toast-bar {
        top: 16px;
        padding: 12px 24px;
        font-size: 14px;
    }

    .config-card {
        border-radius: 14px;
    }

    .card-body {
        padding: 16px;
    }

    .mockup-header {
        aspect-ratio: 16 / 5;
    }

    .mockup-announcement {
        aspect-ratio: 16 / 4;
    }

    .control-item label {
        font-size: 12px;
    }

    .action-row {
        flex-direction: column;
    }

    .btn-save,
    .btn-reset {
        width: 100%;
        text-align: center;
    }

    .page-header {
        margin-bottom: 16px;
        padding-bottom: 12px;
    }

    .page-title {
        font-size: 20px;
    }
}

@media (max-width: 480px) {
    .config-card {
        border-radius: 12px;
    }

    .card-body {
        padding: 12px;
    }

    .card-header {
        padding: 12px 14px;
    }

    .mockup-header {
        aspect-ratio: 16 / 6;
    }

    .mockup-announcement {
        aspect-ratio: 16 / 5;
    }

    .control-slider::-webkit-slider-thumb {
        width: 22px;
        height: 22px;
    }

    .page-title {
        font-size: 18px;
    }

    .toast-bar {
        top: 12px;
        padding: 10px 18px;
        font-size: 13px;
        white-space: normal;
        max-width: calc(100% - 32px);
    }
}
</style>
