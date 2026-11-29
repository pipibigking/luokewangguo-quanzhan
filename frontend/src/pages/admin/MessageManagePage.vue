<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getMessages, markMessageRead, markAllMessagesRead, deleteMessage, getUnreadCount, getMessageAvatars, uploadMessageAvatar, deleteMessageAvatar, getMessageReplies, createMessageReply, deleteMessageReply } from '@/api'
import type { Message, MessageReply } from '@/types'
import type { AvatarItem } from '@/api'
import { createParticleBurst } from '@/utils/helpers/particleEffect'
import AppIcon from '@/components/ui/AppIcon.vue'

const messages = ref<Message[]>([])
const loading = ref(true)
const toastMsg = ref('')
const toastType = ref<'success' | 'error'>('success')
let toastTimer: number | null = null

const AVATAR_FALLBACK_LIST: AvatarItem[] = [
    { id: -1, name: '迪莫', url: '/images/avatar/迪莫.jpg' },
    { id: -2, name: '火花', url: '/images/avatar/火花.jpg' },
    { id: -3, name: '菊花梨', url: '/images/avatar/菊花梨.jpg' },
    { id: -4, name: '喵喵', url: '/images/avatar/喵喵.jpg' },
    { id: -5, name: '水蓝蓝', url: '/images/avatar/水蓝蓝.jpg' },
    { id: -6, name: '鸭吉吉', url: '/images/avatar/鸭吉吉.jpg' }
]

const builtinAvatars = ref<AvatarItem[]>(AVATAR_FALLBACK_LIST)
const customAvatars = ref<AvatarItem[]>([])
const allAvatars = ref<AvatarItem[]>(AVATAR_FALLBACK_LIST)
const deletedGlobalIndices = ref<number[]>([])

function getAvatarSrc(msg: Message): string {
    const idx = msg.avatar_index >= 0 ? msg.avatar_index : (msg.id % 6)
    if (deletedGlobalIndices.value.includes(idx) || idx >= allAvatars.value.length) {
        return AVATAR_FALLBACK_LIST[0].url
    }
    return allAvatars.value[idx]?.url || AVATAR_FALLBACK_LIST[0].url
}

function showToast(msg: string, type: 'success' | 'error' = 'success') {
    toastMsg.value = msg
    toastType.value = type
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = window.setTimeout(() => { toastMsg.value = '' }, 3000)
}

async function loadMessages() {
    loading.value = true
    try {
        const data = await getMessages(true)
        messages.value = data
    } catch {
        showToast('加载留言失败', 'error')
    } finally {
        loading.value = false
    }
}

async function loadAvatars() {
    try {
        const data = await getMessageAvatars()
        builtinAvatars.value = data.builtin.length > 0 ? data.builtin : AVATAR_FALLBACK_LIST
        customAvatars.value = data.custom
        allAvatars.value = [...builtinAvatars.value, ...data.custom]
    } catch {}
}

function notifyUnreadChanged() {
    setTimeout(() => {
        window.dispatchEvent(new CustomEvent('unread-count-changed'))
    }, 0)
}

async function handleMarkRead(msg: Message) {
    if (msg.is_read) return
    try {
        await markMessageRead(msg.id)
        msg.is_read = true
        await fetchUnreadCount()
        notifyUnreadChanged()
    } catch {
        showToast('标记已读失败', 'error')
    }
}

async function handleMarkAllRead() {
    try {
        await markAllMessagesRead()
        messages.value.forEach(m => { m.is_read = true })
        await fetchUnreadCount()
        notifyUnreadChanged()
        showToast('全部标记为已读', 'success')
    } catch {
        showToast('操作失败', 'error')
    }
}

function handleMarkAllReadClick(e: MouseEvent) {
    createParticleBurst(e.currentTarget as HTMLElement, '#06b6d4')
    handleMarkAllRead()
}

async function fetchUnreadCount() {
    try {
        const data = await getUnreadCount()
        unreadMessages.value = data.count
    } catch {}
}

const showDeleteConfirm = ref(false)
const deletingMsg = ref<Message | null>(null)
const deleteSubmitting = ref(false)

function confirmDelete(msg: Message) {
    deletingMsg.value = msg
    showDeleteConfirm.value = true
}

async function handleDeleteConfirm() {
    if (!deletingMsg.value) return
    deleteSubmitting.value = true
    try {
        await deleteMessage(deletingMsg.value.id)
        const updatedMessages = messages.value.filter(m => m.id !== deletingMsg.value!.id)
        messages.value = [...updatedMessages]
        await fetchUnreadCount()
        notifyUnreadChanged()
        showToast('留言已删除', 'success')
    } catch (err) {
        console.error('删除留言失败:', err)
        showToast('删除失败', 'error')
    } finally {
        deleteSubmitting.value = false
        showDeleteConfirm.value = false
        deletingMsg.value = null
    }
}

function cancelDelete() {
    showDeleteConfirm.value = false
    deletingMsg.value = null
}

const uploadUploading = ref(false)
const uploadProgress = ref('')
const showPreviewModal = ref(false)
const previewAvatarUrl = ref('')

const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
const MAX_IMAGE_SIZE = 5 * 1024 * 1024

async function handleAvatarUpload(e: Event) {
    const input = e.target as HTMLInputElement
    const file = input.files?.[0]
    if (!file) return

    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
        showToast('仅支持 JPG、PNG、GIF、WebP 格式', 'error')
        input.value = ''
        return
    }

    if (file.size > MAX_IMAGE_SIZE) {
        showToast('图片大小不能超过 5MB', 'error')
        input.value = ''
        return
    }

    uploadUploading.value = true
    uploadProgress.value = '上传中...'
    try {
        await uploadMessageAvatar(file)
        uploadProgress.value = '上传完成'
        await loadAvatars()
        showToast('头像上传成功', 'success')
    } catch (err) {
        console.error('上传失败:', err)
        showToast('头像上传失败', 'error')
        uploadProgress.value = ''
    } finally {
        uploadUploading.value = false
        input.value = ''
        setTimeout(() => { uploadProgress.value = '' }, 2000)
    }
}

async function handleDeleteCustomAvatar(avatarId: number) {
    const customIdx = customAvatars.value.findIndex(a => a.id === avatarId)
    if (customIdx >= 0) {
        deletedGlobalIndices.value.push(6 + customIdx)
    }
    try {
        await deleteMessageAvatar(avatarId)
        await loadAvatars()
        showToast('头像已删除', 'success')
    } catch {
        showToast('删除失败', 'error')
    }
}

function openPreview(url: string) {
    previewAvatarUrl.value = url
    showPreviewModal.value = true
}

function closePreview() {
    showPreviewModal.value = false
    previewAvatarUrl.value = ''
}

function formatTime(dateStr: string): string {
    if (!dateStr) return ''
    const d = new Date(dateStr + 'Z')
    if (isNaN(d.getTime())) return ''
    const pad = (n: number) => n.toString().padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

const unreadMessages = ref(0)

/* ======== 列表筛选 ======== */
const activeFilter = ref<'all' | 'unread' | 'read' | 'replied'>('all')
const keyword = ref('')

const counts = computed(() => {
    const total = messages.value.length
    const unread = messages.value.filter(m => !m.is_read).length
    const replied = messages.value.filter(m => m.has_reply).length
    return { total, unread, read: total - unread, replied }
})

const filterCount = (key: 'all' | 'unread' | 'read' | 'replied') => {
    if (key === 'all') return counts.value.total
    if (key === 'unread') return counts.value.unread
    if (key === 'read') return counts.value.read
    return counts.value.replied
}

const filteredMessages = computed(() => {
    const kw = keyword.value.trim().toLowerCase()
    return messages.value.filter(msg => {
        if (activeFilter.value === 'unread' && msg.is_read) return false
        if (activeFilter.value === 'read' && !msg.is_read) return false
        if (activeFilter.value === 'replied' && !msg.has_reply) return false
        if (!kw) return true
        const name = (msg.nickname || '').toLowerCase()
        const content = (msg.content || '').toLowerCase()
        return name.includes(kw) || content.includes(kw)
    })
})

const FILTER_TABS = [
    { key: 'all', label: '全部' },
    { key: 'unread', label: '未读' },
    { key: 'read', label: '已读' },
    { key: 'replied', label: '已回复' }
] as const

const replyInput = ref('')
const replyingTo = ref<number | null>(null)
const repliesMap = ref<Record<number, MessageReply[]>>({})
const expandedReplies = ref<Set<number>>(new Set())
const loadingReplies = ref<Set<number>>(new Set())
const selectedReplyAvatar = ref(0)

function openReplyInput(msgId: number) {
    replyingTo.value = msgId
    replyInput.value = ''
    selectedReplyAvatar.value = 0
}

function cancelReply() {
    replyingTo.value = null
    replyInput.value = ''
}

async function toggleReplies(msgId: number) {
    if (expandedReplies.value.has(msgId)) {
        expandedReplies.value.delete(msgId)
        expandedReplies.value = new Set(expandedReplies.value)
        return
    }
    expandedReplies.value = new Set(expandedReplies.value).add(msgId)
    if (!repliesMap.value[msgId]) {
        await loadReplies(msgId)
    }
}

async function loadReplies(msgId: number) {
    if (loadingReplies.value.has(msgId)) return
    loadingReplies.value = new Set(loadingReplies.value).add(msgId)
    try {
        repliesMap.value[msgId] = await getMessageReplies(msgId)
    } catch {
        showToast('加载回复失败', 'error')
    } finally {
        loadingReplies.value.delete(msgId)
        loadingReplies.value = new Set(loadingReplies.value)
    }
}

async function submitReply(msgId: number) {
    const content = replyInput.value.trim()
    if (!content) return
    try {
        const avatarUrl = allAvatars.value[selectedReplyAvatar.value]?.url || AVATAR_FALLBACK_LIST[0].url
        const reply = await createMessageReply(msgId, content, '', avatarUrl)
        if (!repliesMap.value[msgId]) {
            repliesMap.value[msgId] = []
        }
        repliesMap.value[msgId] = [...repliesMap.value[msgId], reply]
        replyInput.value = ''
        replyingTo.value = null
        const msg = messages.value.find(m => m.id === msgId)
        if (msg) {
            msg.has_reply = true
            msg.reply_count = (msg.reply_count || 0) + 1
        }
        if (!expandedReplies.value.has(msgId)) {
            expandedReplies.value = new Set(expandedReplies.value).add(msgId)
        }
        showToast('回复成功', 'success')
    } catch {
        showToast('回复失败', 'error')
    }
}

async function removeReply(replyId: number, msgId: number) {
    try {
        await deleteMessageReply(replyId)
        if (repliesMap.value[msgId]) {
            repliesMap.value[msgId] = repliesMap.value[msgId].filter(r => r.id !== replyId)
            repliesMap.value = { ...repliesMap.value }
        }
        const msg = messages.value.find(m => m.id === msgId)
        if (msg) {
            msg.reply_count = Math.max(0, (msg.reply_count || 1) - 1)
            if (msg.reply_count === 0) {
                msg.has_reply = false
            }
        }
        showToast('回复已删除', 'success')
    } catch {
        showToast('删除回复失败', 'error')
    }
}

function formatReplyTime(dateStr: string): string {
    if (!dateStr) return ''
    const d = new Date(dateStr + 'Z')
    if (isNaN(d.getTime())) return ''
    const pad = (n: number) => n.toString().padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

onMounted(async () => {
    await Promise.all([loadMessages(), loadAvatars()])
    try {
        const data = await getUnreadCount()
        unreadMessages.value = data.count
    } catch {}
})
</script>

<template>
    <div class="message-manage-page">
        <div v-if="toastMsg" class="toast" :class="toastType">{{ toastMsg }}</div>

        <div class="page-header">
            <div class="page-title-wrap">
                <h2 class="page-title">留言管理</h2>
                <p class="page-desc">查看访客留言、回复与自定义头像</p>
            </div>
            <div class="header-actions">
                <button class="btn-read-all" @click="handleMarkAllReadClick">全部已读</button>
            </div>
        </div>

        <!-- 概览 -->
        <div class="stats-row">
            <div class="stat-card">
                <span class="stat-icon stat-icon--blue"><AppIcon name="chat" :size="16" /></span>
                <div class="stat-body">
                    <p class="stat-value">{{ counts.total }}</p>
                    <p class="stat-label">全部留言</p>
                </div>
            </div>
            <div class="stat-card">
                <span class="stat-icon stat-icon--rose"><AppIcon name="bell" :size="16" /></span>
                <div class="stat-body">
                    <p class="stat-value">{{ counts.unread }}</p>
                    <p class="stat-label">未读留言</p>
                </div>
            </div>
            <div class="stat-card">
                <span class="stat-icon stat-icon--green"><AppIcon name="check" :size="16" /></span>
                <div class="stat-body">
                    <p class="stat-value">{{ counts.replied }}</p>
                    <p class="stat-label">已回复</p>
                </div>
            </div>
            <div class="stat-card">
                <span class="stat-icon stat-icon--amber"><AppIcon name="user" :size="16" /></span>
                <div class="stat-body">
                    <p class="stat-value">{{ customAvatars.length }}</p>
                    <p class="stat-label">自定义头像</p>
                </div>
            </div>
        </div>

        <div class="content-layout">
            <div class="main-content">
                <div class="list-toolbar">
                    <div class="filter-tabs">
                        <button
                            v-for="tab in FILTER_TABS"
                            :key="tab.key"
                            class="filter-tab"
                            :class="{ active: activeFilter === tab.key }"
                            @click="activeFilter = tab.key"
                        >
                            {{ tab.label }}
                            <span class="tab-count">{{ filterCount(tab.key) }}</span>
                        </button>
                    </div>
                    <div class="list-search">
                        <AppIcon name="search" :size="14" />
                        <input v-model="keyword" type="text" placeholder="搜索昵称或内容" />
                    </div>
                </div>

                <div v-if="loading" class="state-container">
                    <div class="loading-spinner"></div>
                    <p class="state-text">正在加载留言...</p>
                </div>

                <div v-else-if="messages.length === 0" class="empty-state">
                    <div class="empty-icon"><AppIcon name="chat" :size="44" /></div>
                    <p class="empty-text">暂无留言</p>
                </div>

                <div v-else-if="filteredMessages.length === 0" class="empty-state">
                    <div class="empty-icon"><AppIcon name="search" :size="40" /></div>
                    <p class="empty-text">没有符合条件的留言</p>
                    <button class="empty-reset" @click="activeFilter = 'all'; keyword = ''">清除筛选</button>
                </div>

                <div v-else class="message-list">
                    <div
                        v-for="(msg, index) in filteredMessages"
                        :key="msg.id ?? `msg-${index}`"
                        class="message-card"
                        :class="{ unread: !msg.is_read }"
                        @click="handleMarkRead(msg)"
                    >
                        <div class="message-header">
                            <div class="message-user">
                                <img :src="getAvatarSrc(msg)" class="user-avatar-img" :alt="msg.nickname || '用户'">
                                <span class="user-name">{{ msg.nickname || '匿名用户' }}</span>
                                <span v-if="!msg.is_read" class="unread-dot"></span>
                            </div>
                            <div class="message-meta">
                                <span class="message-time">{{ formatTime(msg.created_at) }}</span>
                                <div class="footer-actions">
                                    <button v-if="msg.has_reply" class="btn-toggle-replies" @click.stop="toggleReplies(msg.id)">
                                        {{ expandedReplies.has(msg.id) ? '收起' : '回复' }} {{ msg.reply_count }}
                                    </button>
                                    <button class="btn-reply-msg" @click.stop="openReplyInput(msg.id)" title="回复">
                                        <AppIcon name="send" :size="13" />
                                    </button>
                                    <button class="btn-delete-msg" @click.stop="confirmDelete(msg)" title="删除留言"><AppIcon name="trash" :size="13" /></button>
                                </div>
                            </div>
                        </div>
                        <div class="message-body">
                            <p class="message-content">{{ msg.content || '' }}</p>
                        </div>
                        <div v-if="expandedReplies.has(msg.id)" class="replies-section">
                            <div v-if="loadingReplies.has(msg.id)" class="replies-loading">加载中...</div>
                            <template v-else>
                                <div v-if="repliesMap[msg.id]?.length" class="reply-list">
                                    <div v-for="reply in repliesMap[msg.id]" :key="reply.id" class="reply-item" :class="{ 'user-reply': reply.nickname }">
                                        <div class="reply-header">
                                            <div class="reply-badge-wrapper">
                                                <img v-if="reply.nickname && reply.avatar_url" :src="reply.avatar_url" class="reply-badge-avatar" alt="头像">
                                                <span v-if="reply.nickname" class="reply-badge user">{{ reply.nickname }}</span>
                                                <span v-else class="reply-badge admin">管理员回复</span>
                                            </div>
                                            <span class="reply-time">{{ formatReplyTime(reply.created_at) }}</span>
                                            <button class="btn-delete-reply" @click.stop="removeReply(reply.id, msg.id)" title="删除回复"><AppIcon name="x" :size="12" /></button>
                                        </div>
                                        <p class="reply-content">{{ reply.content }}</p>
                                    </div>
                                </div>
                                <div v-else class="replies-empty">暂无回复</div>
                            </template>
                        </div>
                        <div v-if="replyingTo === msg.id" class="reply-input-area">
                            <div class="reply-target-info">
                                <span class="reply-target-label">回复对象：</span>
                                <img :src="getAvatarSrc(msg)" class="reply-target-avatar" :alt="msg.nickname || '用户'">
                                <span class="reply-target-name">{{ msg.nickname || '匿名用户' }}</span>
                            </div>
                            <div class="reply-avatar-select">
                                <span class="reply-avatar-label">选择头像：</span>
                                <div class="reply-avatar-options">
                                    <button
                                        v-for="(avatar, index) in allAvatars.slice(0, 6)"
                                        :key="index"
                                        class="reply-avatar-btn"
                                        :class="{ active: selectedReplyAvatar === index }"
                                        @click="selectedReplyAvatar = index"
                                        :title="avatar.name"
                                    >
                                        <img :src="avatar.url" :alt="avatar.name">
                                    </button>
                                </div>
                            </div>
                            <textarea v-model="replyInput" class="reply-textarea" placeholder="输入回复内容..." rows="2" @keydown.enter.ctrl="submitReply(msg.id)"></textarea>
                            <div class="reply-input-actions">
                                <button class="btn-cancel-reply" @click.stop="cancelReply">取消</button>
                                <button class="btn-submit-reply" @click.stop="submitReply(msg.id)">发送回复</button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="avatar-manage-panel">
                <h3 class="avatar-manage-title">
                    头像管理
                    <span class="avatar-count">{{ allAvatars.length }}</span>
                </h3>

                <div class="avatar-upload-area">
                    <label class="upload-avatar-btn" :class="{ uploading: uploadUploading }">
                        <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" @change="handleAvatarUpload" />
                        <span v-if="uploadProgress">{{ uploadProgress }}</span>
                        <span v-else>+ 上传新头像</span>
                    </label>
                </div>

                <div v-if="customAvatars.length > 0" class="custom-avatars">
                    <h4 class="sub-title">自定义头像</h4>
                    <div class="avatar-grid">
                        <div v-for="avatar in customAvatars" :key="avatar.id" class="avatar-item">
                            <div class="avatar-preview-wrap" @click="openPreview(avatar.url)">
                                <img :src="avatar.url" :alt="avatar.name" class="avatar-preview-img" />
                                <button class="avatar-remove-btn" @click.stop="handleDeleteCustomAvatar(avatar.id)" title="删除"><AppIcon name="x" :size="14" /></button>
                            </div>
                            <span class="avatar-name">{{ avatar.name }}</span>
                        </div>
                    </div>
                </div>

                <p v-else class="no-avatar-hint">还没有自定义头像，点击上方按钮上传</p>
            </div>
        </div>

        <div v-if="showDeleteConfirm" class="confirm-overlay" @click="cancelDelete">
            <div class="confirm-dialog" @click.stop>
                <div class="confirm-icon"><AppIcon name="alert" :size="44" /></div>
                <p class="confirm-text">是否删除此留言？</p>
                <p v-if="deletingMsg" class="confirm-detail">{{ deletingMsg.nickname }}：{{ deletingMsg.content?.slice(0, 30) }}{{ (deletingMsg.content?.length || 0) > 30 ? '...' : '' }}</p>
                <div class="confirm-actions">
                    <button class="confirm-btn cancel" :disabled="deleteSubmitting" @click="cancelDelete">取消</button>
                    <button class="confirm-btn agree" :disabled="deleteSubmitting" @click="handleDeleteConfirm">
                        <span v-if="deleteSubmitting" class="btn-spinner"></span>
                        <span v-else>同意</span>
                    </button>
                </div>
            </div>
        </div>

        <div v-if="showPreviewModal" class="preview-overlay" @click="closePreview">
            <div class="preview-content" @click.stop>
                <button class="preview-close-btn" @click="closePreview"><AppIcon name="x" :size="16" /></button>
                <img :src="previewAvatarUrl" alt="头像预览" class="preview-image" />
            </div>
        </div>
    </div>
</template>

<style scoped>
.message-manage-page {
    position: relative;
    min-height: 100%;
}

.message-manage-page::before {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: url('/images/bg/抹茶布丁绿色爱心.png') center center / cover no-repeat;
    z-index: -2;
}

.message-manage-page::after {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: rgba(241, 245, 249, 0.25);
    z-index: -1;
}

.toast {
    position: fixed;
    top: 24px;
    left: 50%;
    transform: translateX(-50%);
    padding: 12px 28px;
    border-radius: 12px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    z-index: 2000;
    animation: toastIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
    box-shadow: 0 8px 28px rgba(15, 23, 42, 0.3);
}

.toast.success {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.toast.error {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
}

@keyframes toastIn {
    from { opacity: 0; transform: translateX(-50%) translateY(-20px) scale(0.9); }
    to { opacity: 1; transform: translateX(-50%) translateY(0) scale(1); }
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

.header-actions {
    display: flex;
    gap: 12px;
}

.btn-read-all {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 24px;
    border: none;
    border-radius: 50px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 6px 20px rgba(6, 182, 212, 0.35);
    position: relative;
    overflow: hidden;
    letter-spacing: 0.5px;
}

.btn-read-all::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
    transition: left 0.6s;
}

.btn-read-all:hover::before {
    left: 100%;
}

.btn-read-all:hover {
    transform: translateY(-3px) scale(1.02);
    box-shadow: 0 10px 28px rgba(6, 182, 212, 0.5), 0 0 0 4px rgba(6, 182, 212, 0.1);
}

.btn-read-all:active {
    transform: translateY(-1px) scale(0.97);
    box-shadow: 0 4px 12px rgba(6, 182, 212, 0.3);
}

.content-layout {
    display: flex;
    gap: 24px;
    align-items: flex-start;
}

.main-content {
    flex: 1;
    min-width: 0;
}

.avatar-manage-panel {
    width: 260px;
    background: rgba(255, 255, 255, 0.6);
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 2px 8px rgba(15,23,42,0.04);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(226, 232, 240, 0.4);
    flex-shrink: 0;
}

.avatar-manage-title {
    font-size: 16px;
    font-weight: 700;
    color: #1e293b;
    margin: 0 0 16px 0;
}

.sub-title {
    font-size: 13px;
    font-weight: 600;
    color: #64748b;
    margin: 16px 0 10px 0;
}

.upload-avatar-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 12px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    color: #475569;
    background: #f8fafc;
    border: 2px dashed #cbd5e1;
    cursor: pointer;
    transition: all 0.2s ease;
}

.upload-avatar-btn:hover {
    border-color: #2563eb;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.04);
}

.upload-avatar-btn.uploading {
    opacity: 0.6;
    cursor: not-allowed;
    pointer-events: none;
}

.upload-avatar-btn input[type="file"] {
    display: none;
}

.avatar-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
}

.avatar-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
}

.avatar-preview-wrap {
    width: 72px;
    height: 72px;
    border-radius: 12px;
    overflow: visible;
    border: 2px solid #e2e8f0;
    position: relative;
    cursor: pointer;
    transition: border-color 0.2s;
}

.avatar-preview-wrap:hover {
    border-color: #06b6d4;
}

.avatar-preview-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    border-radius: 10px;
}

.avatar-remove-btn {
    position: absolute;
    top: -10px;
    right: -10px;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    border: 2px solid #fff;
    background: #ef4444;
    color: #fff;
    font-size: 16px;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0;
    transition: opacity 0.2s, transform 0.2s;
    line-height: 1;
    padding: 0;
    z-index: 3;
    box-shadow: 0 2px 6px rgba(0,0,0,0.2);
}

.avatar-item:hover .avatar-remove-btn {
    opacity: 1;
}

.avatar-remove-btn:hover {
    transform: scale(1.2);
    background: #dc2626;
}

.avatar-name {
    font-size: 11px;
    color: #64748b;
    font-weight: 500;
}

.no-avatar-hint {
    font-size: 12px;
    color: #94a3b8;
    text-align: center;
    margin: 24px 0 8px;
    line-height: 1.6;
}

/* ======== 预览弹窗 ======== */
.preview-overlay {
    position: fixed;
    inset: 0;
    background: rgba(10, 15, 37, 0.75);
    backdrop-filter: blur(10px);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 3000;
    animation: overlayFadeIn 0.2s ease;
}

.preview-content {
    position: relative;
    max-width: 80vw;
    max-height: 80vh;
    animation: dialogPopIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.preview-image {
    max-width: 100%;
    max-height: 80vh;
    border-radius: 16px;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.5);
}

.preview-close-btn {
    position: absolute;
    top: -16px;
    right: -16px;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    border: 2px solid rgba(255,255,255,0.3);
    background: rgba(0,0,0,0.5);
    color: #fff;
    font-size: 20px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s;
    line-height: 1;
}

.preview-close-btn:hover {
    background: rgba(239,68,68,0.8);
    transform: rotate(90deg);
    border-color: transparent;
}

.state-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 80px 20px;
    background: linear-gradient(145deg, rgba(255,255,255,0.55) 0%, rgba(248,250,252,0.5) 100%);
    border-radius: 20px;
    box-shadow: 0 6px 24px rgba(15,23,42,0.1);
    backdrop-filter: blur(6px);
}

.loading-spinner {
    width: 48px;
    height: 48px;
    border: 4px solid rgba(99,102,241,0.15);
    border-top-color: #6366f1;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
    margin-bottom: 20px;
}

@keyframes spin { to { transform: rotate(360deg); } }

.state-text {
    font-size: 15px;
    color: #475569;
    font-weight: 600;
}

.empty-state {
    text-align: center;
    padding: 80px 20px;
    background: linear-gradient(145deg, rgba(255,255,255,0.96) 0%, rgba(248,250,252,0.92) 100%);
    border-radius: 20px;
    box-shadow: 0 6px 24px rgba(15,23,42,0.1);
}

.empty-icon {
    font-size: 64px;
    margin-bottom: 16px;
}

.empty-text {
    font-size: 18px;
    color: #94a3b8;
    font-weight: 600;
}

.message-list {
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.message-card {
    background: rgba(255, 255, 255, 0.55);
    border-radius: 16px;
    padding: 20px 24px;
    border: 2px solid rgba(226, 232, 240, 0.4);
    cursor: pointer;
    transition: all 0.25s ease;
    box-shadow: 0 2px 8px rgba(15,23,42,0.04);
    backdrop-filter: blur(6px);
}

.message-card:hover {
    border-color: #4CAF50;
    box-shadow: 0 6px 24px rgba(76,175,80,0.15);
    transform: translateY(-2px);
}

.message-card.unread {
    border-color: #f59e0b;
    background: linear-gradient(135deg, #fffbeb 0%, #fff 100%);
    box-shadow: 0 2px 12px rgba(245,158,11,0.1);
}

.message-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.message-user {
    display: flex;
    align-items: center;
    gap: 10px;
}

.user-avatar-img {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    object-fit: cover;
    border: 2px solid #e2e8f0;
}

.user-name {
    font-size: 15px;
    font-weight: 700;
    color: #1e293b;
}

.unread-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #ef4444;
    box-shadow: 0 0 8px rgba(239,68,68,0.5);
    animation: dotPulse 2s ease-in-out infinite;
}

@keyframes dotPulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.5); }
}

.message-time {
    font-size: 13px;
    color: #94a3b8;
    font-weight: 500;
}

.message-body {
    margin-bottom: 12px;
}

.message-content {
    font-size: 15px;
    color: #334155;
    line-height: 1.7;
    margin: 0;
    word-break: break-all;
}

.btn-delete-msg {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    border: none;
    background: transparent;
    font-size: 14px;
    cursor: pointer;
    transition: all 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
}

.btn-delete-msg:hover {
    background: rgba(239,68,68,0.12);
    box-shadow: 0 4px 12px rgba(239,68,68,0.25);
    transform: scale(1.1);
}

.footer-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.btn-toggle-replies {
    padding: 4px 12px;
    border-radius: 6px;
    border: 1px solid #3b82f6;
    background: rgba(59,130,246,0.1);
    color: #3b82f6;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.2s;
}

.btn-toggle-replies:hover {
    background: rgba(59,130,246,0.2);
}

.btn-reply-msg {
    padding: 4px 12px;
    border-radius: 6px;
    border: 1px solid #14b8a6;
    background: rgba(20,184,166,0.1);
    color: #0f766e;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s;
}

.btn-reply-msg:hover {
    background: rgba(20,184,166,0.2);
    transform: scale(1.04);
}

.replies-section {
    margin-top: 12px;
    padding: 12px;
    border-radius: 8px;
    background: rgba(255,255,255,0.75);
    border: 1px solid rgba(20,184,166,0.2);
}

.replies-loading {
    text-align: center;
    color: #0f766e;
    font-size: 13px;
    padding: 8px;
}

.reply-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.reply-item {
    padding: 10px 12px;
    border-radius: 8px;
    background: rgba(255,255,255,0.9);
    border: 1px solid rgba(20,184,166,0.15);
}

.reply-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
}

.reply-badge-wrapper {
    display: flex;
    align-items: center;
    gap: 6px;
}

.reply-badge-avatar {
    width: 20px;
    height: 20px;
    border-radius: 50%;
    object-fit: cover;
    border: 1px solid rgba(20, 184, 166, 0.25);
}

.reply-badge {
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
}

.reply-badge.admin {
    background: linear-gradient(135deg, #14b8a6, #0d9488);
    color: #fff;
}

.reply-badge.user {
    background: linear-gradient(135deg, #f59e0b, #d97706);
    color: #fff;
}

.reply-item.user-reply {
    background: rgba(255, 251, 235, 0.9);
    border-color: rgba(245, 158, 11, 0.2);
}

.reply-time {
    font-size: 12px;
    color: #64748b;
    flex: 1;
}

.btn-delete-reply {
    width: 20px;
    height: 20px;
    border-radius: 4px;
    border: none;
    background: transparent;
    color: #94a3b8;
    font-size: 16px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s;
}

.btn-delete-reply:hover {
    background: rgba(239,68,68,0.15);
    color: #ef4444;
}

.reply-content {
    font-size: 14px;
    color: #0f172a;
    line-height: 1.6;
    margin: 0;
    font-weight: 500;
}

.replies-empty {
    text-align: center;
    color: #64748b;
    font-size: 13px;
    padding: 8px;
}

.reply-input-area {
    margin-top: 12px;
    padding: 12px;
    border-radius: 8px;
    background: rgba(255,255,255,0.8);
    border: 1px solid rgba(20,184,166,0.25);
}

.reply-target-info {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
    font-size: 13px;
}

.reply-target-label {
    color: #64748b;
    font-weight: 600;
}

.reply-target-avatar {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    object-fit: cover;
    border: 1px solid #e2e8f0;
}

.reply-target-name {
    color: #0f172a;
    font-weight: 700;
}

.reply-avatar-select {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
}

.reply-avatar-label {
    font-size: 12px;
    color: #64748b;
    font-weight: 600;
    white-space: nowrap;
}

.reply-avatar-options {
    display: flex;
    gap: 6px;
}

.reply-avatar-btn {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 2px solid transparent;
    background: transparent;
    cursor: pointer;
    padding: 0;
    overflow: hidden;
    transition: all 0.2s ease;
    opacity: 0.6;
}

.reply-avatar-btn:hover {
    opacity: 0.9;
    transform: scale(1.1);
}

.reply-avatar-btn.active {
    border-color: #14b8a6;
    opacity: 1;
    transform: scale(1.15);
    box-shadow: 0 0 0 2px rgba(20,184,166,0.3);
}

.reply-avatar-btn img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.reply-textarea {
    width: 100%;
    padding: 10px 14px;
    border-radius: 8px;
    border: 1px solid rgba(20,184,166,0.3);
    background: #fff;
    color: #0f172a;
    font-size: 14px;
    font-weight: 500;
    line-height: 1.7;
    resize: vertical;
    outline: none;
    transition: border-color 0.2s, background 0.2s;
    font-family: inherit;
}

.reply-textarea::placeholder {
    color: #94a3b8;
}

.reply-textarea:focus {
    border-color: #14b8a6;
    background: #fff;
    box-shadow: 0 0 0 3px rgba(20,184,166,0.15);
}

.reply-input-actions {
    display: flex;
    gap: 8px;
    justify-content: flex-end;
    margin-top: 8px;
}

.btn-cancel-reply {
    padding: 6px 16px;
    border-radius: 6px;
    border: 1px solid #cbd5e1;
    background: #fff;
    color: #64748b;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s;
}

.btn-cancel-reply:hover {
    background: #f1f5f9;
    color: #475569;
    border-color: #94a3b8;
}

.btn-submit-reply {
    padding: 6px 16px;
    border-radius: 6px;
    border: none;
    background: linear-gradient(135deg, #14b8a6, #0d9488);
    color: #fff;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s;
}

.btn-submit-reply:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(20,184,166,0.35);
}

.confirm-overlay {
    position: fixed;
    inset: 0;
    background: rgba(10, 15, 37, 0.6);
    backdrop-filter: blur(6px);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 2000;
    animation: overlayFadeIn 0.2s ease;
}

@keyframes overlayFadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.confirm-dialog {
    background: #fff;
    border-radius: 20px;
    padding: 36px 40px 28px;
    width: 380px;
    max-width: 90vw;
    text-align: center;
    box-shadow: 0 24px 64px rgba(15, 23, 42, 0.35);
    animation: dialogPopIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes dialogPopIn {
    from { opacity: 0; transform: scale(0.9) translateY(20px); }
    to { opacity: 1; transform: scale(1) translateY(0); }
}

.confirm-icon {
    font-size: 48px;
    margin-bottom: 12px;
}

.confirm-text {
    font-size: 18px;
    font-weight: 700;
    color: #1e293b;
    margin: 0 0 8px;
}

.confirm-detail {
    font-size: 13px;
    color: #64748b;
    margin: 0 0 24px;
    line-height: 1.5;
    word-break: break-all;
}

.confirm-actions {
    display: flex;
    gap: 12px;
    justify-content: center;
}

.confirm-btn {
    padding: 10px 36px;
    border-radius: 12px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.25s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-width: 100px;
}

.confirm-btn.cancel {
    border: 2px solid #e2e8f0;
    background: #fff;
    color: #475569;
}

.confirm-btn.cancel:hover {
    border-color: #94a3b8;
    background: #f8fafc;
    transform: translateY(-2px);
}

.confirm-btn.agree {
    border: none;
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: #fff;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
}

.confirm-btn.agree:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(37, 99, 235, 0.5);
}

.confirm-btn.agree:active {
    transform: translateY(0) scale(0.97);
}

.confirm-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.btn-spinner {
    width: 16px;
    height: 16px;
    border: 2px solid rgba(255,255,255,0.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
}

@media (max-width: 900px) {
    .content-layout {
        flex-direction: column-reverse;
    }
    .avatar-manage-panel {
        width: 100%;
    }
}

/* ======== 移动端适配 ======== */
@media (max-width: 768px) {
    .page-header {
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 16px;
        padding-bottom: 12px;
    }

    .page-title {
        font-size: 20px;
    }

    .btn-read-all {
        padding: 8px 16px;
        font-size: 13px;
    }

    .content-layout {
        gap: 16px;
    }

    .avatar-manage-panel {
        padding: 14px;
        border-radius: 14px;
    }

    .avatar-manage-title {
        font-size: 15px;
        margin-bottom: 12px;
    }

    .avatar-grid {
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
    }

    .avatar-preview-wrap {
        width: 64px;
        height: 64px;
    }

    .message-card {
        padding: 14px 14px;
        border-radius: 14px;
    }

    .message-header {
        flex-wrap: wrap;
        gap: 6px;
    }

    .user-name {
        font-size: 14px;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .message-time {
        font-size: 12px;
    }

    .message-content {
        font-size: 14px;
    }

    .footer-actions {
        gap: 6px;
    }

    .btn-toggle-replies,
    .btn-reply-msg {
        padding: 6px 10px;
        font-size: 12px;
    }

    .btn-delete-msg {
        width: 36px;
        height: 36px;
    }

    .replies-section {
        padding: 10px;
    }

    .reply-header {
        flex-wrap: wrap;
        gap: 6px;
    }

    .reply-input-area {
        padding: 10px;
    }

    .reply-target-info {
        flex-wrap: wrap;
    }

    .reply-avatar-select {
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
    }

    .reply-avatar-options {
        flex-wrap: wrap;
    }

    .reply-avatar-btn {
        width: 32px;
        height: 32px;
    }

    .reply-input-actions {
        flex-wrap: wrap;
    }

    .btn-cancel-reply,
    .btn-submit-reply {
        flex: 1 1 0;
        min-width: 0;
        padding: 9px 12px;
    }

    .confirm-dialog {
        width: 92vw;
        max-width: 92vw;
        padding: 24px 18px 20px;
        max-height: 86vh;
        overflow-y: auto;
    }

    .confirm-text {
        font-size: 16px;
    }

    .confirm-actions {
        gap: 10px;
        flex-wrap: wrap;
    }

    .confirm-btn {
        flex: 1 1 0;
        min-width: 0;
        padding: 10px 14px;
        font-size: 14px;
    }

    .preview-content {
        max-width: 92vw;
    }

    .preview-image {
        max-width: 100%;
        max-height: 70vh;
    }

    .toast {
        max-width: 92vw;
        font-size: 13px;
        padding: 10px 18px;
        box-sizing: border-box;
    }
}

@media (max-width: 480px) {
    .page-title {
        font-size: 18px;
    }

    .btn-read-all {
        padding: 7px 12px;
        font-size: 12px;
    }

    .avatar-manage-panel {
        padding: 12px;
    }

    .avatar-grid {
        grid-template-columns: repeat(2, 1fr);
    }

    .message-card {
        padding: 12px 12px;
    }

    .user-avatar-img {
        width: 32px;
        height: 32px;
    }

    .message-content {
        font-size: 13px;
    }

    .btn-toggle-replies,
    .btn-reply-msg {
        padding: 5px 8px;
        font-size: 11px;
    }

    .reply-content {
        font-size: 12px;
    }

    .reply-textarea {
        font-size: 13px;
        padding: 8px 10px;
    }

    .btn-cancel-reply,
    .btn-submit-reply {
        padding: 8px 10px;
        font-size: 12px;
    }

    .confirm-dialog {
        width: 94vw;
        max-width: 94vw;
        padding: 20px 14px 16px;
    }

    .confirm-text {
        font-size: 15px;
    }

    .confirm-btn {
        padding: 9px 12px;
        font-size: 13px;
    }
}

/* ======== 手机端补充适配 ======== */
@media (max-width: 768px) {
    .page-header .header-actions {
        width: 100%;
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }

    .page-header .btn-read-all {
        flex: 1 1 auto;
        justify-content: center;
    }

    .content-layout {
        flex-direction: column;
    }

    .avatar-manage-panel {
        width: 100%;
    }

    .message-header {
        align-items: flex-start;
    }

    .message-content {
        overflow-wrap: anywhere;
        word-break: break-word;
    }

    .reply-item {
        margin-left: 0;
        padding: 10px 12px;
    }

    .reply-input-actions {
        flex-wrap: wrap;
        gap: 8px;
    }

    .btn-cancel-reply,
    .btn-submit-reply {
        flex: 1 1 0;
        min-width: 0;
    }
}

@media (max-width: 480px) {
    .message-card {
        padding: 12px;
    }

    .message-header {
        gap: 5px;
    }

    .user-name {
        max-width: 62vw;
    }

    .avatar-grid {
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
    }

    .confirm-dialog {
        width: 94vw;
        padding: 18px 14px;
    }
}

/* ═════════ 留言管理：视觉迭代 ═════════ */
.message-manage-page {
    max-width: 1240px;
    margin: 0 auto;
}

.page-header {
    align-items: flex-end;
}

.page-title-wrap {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
}

.page-desc {
    margin: 0;
    font-size: 12.5px;
    color: #94a3b8;
}

/* 概览卡 */
.stats-row {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}

.stat-card {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 14px;
    border-radius: 14px;
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.22);
    box-shadow: 0 10px 24px -22px rgba(15, 23, 42, 0.6);
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.stat-card:hover {
    border-color: rgba(59, 130, 246, 0.35);
    box-shadow: 0 12px 26px -20px rgba(37, 99, 235, 0.55);
}

.stat-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.stat-icon--blue {
    background: rgba(37, 99, 235, 0.1);
    color: #2563eb;
}

.stat-icon--rose {
    background: rgba(244, 63, 94, 0.1);
    color: #e11d48;
}

.stat-icon--green {
    background: rgba(16, 185, 129, 0.1);
    color: #059669;
}

.stat-icon--amber {
    background: rgba(245, 158, 11, 0.12);
    color: #d97706;
}

.stat-body {
    min-width: 0;
}

.stat-value {
    margin: 0;
    font-size: 19px;
    font-weight: 800;
    line-height: 1.15;
    color: #1e293b;
    letter-spacing: -0.2px;
}

.stat-label {
    margin: 0;
    font-size: 11.5px;
    color: #94a3b8;
}

/* 工具条 */
.list-toolbar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 12px;
}

.filter-tabs {
    display: inline-flex;
    gap: 3px;
    padding: 3px;
    border-radius: 11px;
    background: #f1f5fb;
    border: 1px solid rgba(148, 163, 184, 0.2);
}

.filter-tab {
    height: 28px;
    padding: 0 11px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: #64748b;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    white-space: nowrap;
    transition: background 0.16s ease, color 0.16s ease, box-shadow 0.16s ease;
}

.filter-tab:hover {
    background: rgba(37, 99, 235, 0.07);
    color: #2563eb;
}

.filter-tab.active {
    background: #ffffff;
    color: #1e293b;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.14);
}

.tab-count {
    min-width: 16px;
    padding: 1px 5px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.16);
    color: #94a3b8;
    font-size: 10.5px;
    font-weight: 700;
    text-align: center;
}

.filter-tab.active .tab-count {
    background: rgba(37, 99, 235, 0.12);
    color: #2563eb;
}

.list-search {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 32px;
    padding: 0 10px;
    margin-left: auto;
    min-width: 210px;
    border-radius: 10px;
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.26);
    color: #94a3b8;
    transition: border-color 0.16s ease, box-shadow 0.16s ease;
}

.list-search:focus-within {
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
}

.list-search input {
    flex: 1;
    min-width: 0;
    border: none;
    background: transparent;
    outline: none;
    font-size: 12.5px;
    color: #334155;
}

/* 留言卡 */
.message-card {
    position: relative;
    overflow: hidden;
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.22);
    box-shadow: 0 10px 24px -24px rgba(15, 23, 42, 0.7);
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.message-card:hover {
    border-color: rgba(96, 165, 250, 0.5);
    box-shadow: 0 12px 26px -20px rgba(37, 99, 235, 0.45);
}

.message-card.unread::before {
    content: '';
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 3px;
    background: linear-gradient(180deg, #38bdf8, #2563eb);
}

.user-avatar-img {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    object-fit: cover;
    border: 1px solid rgba(148, 163, 184, 0.3);
    flex-shrink: 0;
}

.empty-reset {
    margin-top: 10px;
    height: 30px;
    padding: 0 14px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    background: #ffffff;
    color: #475569;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
}

.empty-reset:hover {
    border-color: #93c5fd;
    color: #2563eb;
}

/* 头像面板 */
.avatar-manage-panel {
    position: sticky;
    top: 16px;
    align-self: flex-start;
    box-shadow: 0 12px 28px -26px rgba(15, 23, 42, 0.7);
}

.avatar-manage-title {
    display: flex;
    align-items: center;
    gap: 8px;
}

.avatar-count {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 20px;
    height: 19px;
    padding: 0 6px;
    border-radius: 999px;
    background: rgba(37, 99, 235, 0.1);
    color: #2563eb;
    font-size: 11px;
    font-weight: 800;
}

@media (max-width: 860px) {
    .stats-row {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 768px) {
    .message-manage-page {
        max-width: none;
    }

    .page-header {
        align-items: flex-start;
    }

    .stats-row {
        gap: 8px;
        margin-bottom: 12px;
    }

    .stat-card {
        padding: 10px 12px;
        gap: 8px;
        border-radius: 12px;
    }

    .stat-icon {
        width: 30px;
        height: 30px;
        border-radius: 9px;
    }

    .stat-value {
        font-size: 17px;
    }

    .list-toolbar {
        gap: 8px;
        margin-bottom: 10px;
    }

    .filter-tabs {
        width: 100%;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
    }

    .filter-tabs::-webkit-scrollbar {
        display: none;
    }

    .filter-tab {
        flex: 0 0 auto;
    }

    .list-search {
        width: 100%;
        min-width: 0;
        margin-left: 0;
    }

    .avatar-manage-panel {
        position: static;
        width: 100%;
    }
}

/* ═════════ 留言卡紧凑化 ═════════ */
.message-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.message-card {
    padding: 11px 13px;
    border-radius: 13px;
}

.message-card.unread {
    background: #ffffff;
    border-color: rgba(59, 130, 246, 0.38);
    box-shadow: 0 8px 20px -20px rgba(37, 99, 235, 0.6);
}

.message-card:hover {
    transform: none;
}

.message-header {
    margin-bottom: 5px;
}

.user-avatar-img {
    width: 30px;
    height: 30px;
    border-width: 1px;
}

.user-name {
    font-size: 13.5px;
}

.message-time {
    font-size: 11.5px;
}

.unread-dot {
    width: 6px;
    height: 6px;
    animation: none;
    box-shadow: none;
}

.message-body {
    margin-bottom: 6px;
    padding-left: 38px;
}

.message-content {
    font-size: 13.5px;
    line-height: 1.6;
    word-break: break-word;
}

.footer-actions {
    margin-left: auto;
    gap: 6px;
}

.btn-toggle-replies,
.btn-reply-msg {
    height: 26px;
    padding: 0 10px;
    font-size: 12px;
    border-radius: 8px;
}

.btn-delete-msg {
    width: 26px;
    height: 26px;
    border-radius: 8px;
}

.replies-section {
    margin-top: 8px;
}

.reply-item {
    padding: 8px 10px;
    border-radius: 10px;
}

.reply-content {
    font-size: 12.5px;
    line-height: 1.55;
}

.reply-input-area {
    margin-top: 8px;
    padding: 10px;
    border-radius: 12px;
}

@media (max-width: 768px) {
    .message-card {
        padding: 10px 11px;
        border-radius: 12px;
    }

    .message-body {
        padding-left: 34px;
    }

    .message-content {
        font-size: 13px;
    }

    .message-header {
        margin-bottom: 4px;
    }

    .user-avatar-img {
        width: 26px;
        height: 26px;
    }

    .message-list {
        gap: 8px;
    }
}

/* 操作按钮并入标题行，卡片进一步压缩 */
.message-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
}

.message-body {
    padding-left: 38px;
    margin-bottom: 0;
}

.footer-actions {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-left: 0;
}

.btn-toggle-replies,
.btn-reply-msg,
.btn-delete-msg {
    width: 24px;
    height: 24px;
    min-width: 24px;
    padding: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 7px;
    font-size: 11px;
    font-weight: 700;
    border: 1px solid rgba(148, 163, 184, 0.3);
    background: #ffffff;
    color: #64748b;
    cursor: pointer;
    transition: all 0.16s ease;
}

.btn-toggle-replies {
    width: auto;
    padding: 0 7px;
    gap: 2px;
    color: #2563eb;
    border-color: rgba(59, 130, 246, 0.3);
    background: rgba(37, 99, 235, 0.06);
}

.btn-toggle-replies:hover,
.btn-reply-msg:hover {
    color: #1d4ed8;
    border-color: #93c5fd;
    background: rgba(37, 99, 235, 0.12);
}

.btn-delete-msg:hover {
    color: #ef4444;
    border-color: rgba(239, 68, 68, 0.4);
    background: rgba(239, 68, 68, 0.08);
}

.message-card {
    padding: 8px 12px;
}

.user-avatar-img {
    width: 24px;
    height: 24px;
}

.user-name {
    font-size: 13px;
}

.message-body {
    padding-left: 32px;
}

.message-content {
    font-size: 13px;
    line-height: 1.5;
}

.btn-toggle-replies,
.btn-reply-msg,
.btn-delete-msg {
    width: 22px;
    height: 22px;
    min-width: 22px;
}

.message-list {
    gap: 7px;
}

@media (max-width: 768px) {
    .message-meta {
        gap: 6px;
    }

    .message-time {
        display: none;
    }

    .message-body {
        padding-left: 34px;
    }

    .btn-toggle-replies,
    .btn-reply-msg,
    .btn-delete-msg {
        width: 26px;
        height: 26px;
        min-width: 26px;
    }
}
</style>
