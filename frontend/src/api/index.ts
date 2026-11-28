import axios from 'axios'
import type { Pet, Announcement, Message, MessageReply } from '@/types'

const api = axios.create({
    baseURL: '/api',
    timeout: 10000
})

api.interceptors.request.use((config) => {
    const token = localStorage.getItem('admin_token')
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

// ======== 精灵 API ========

export async function getPets(
    group?: string,
    search?: string,
    sortBy: string = 'id',
    sortOrder: 'asc' | 'desc' = 'asc',
    attribute?: string,
    includeInactive: boolean = false
): Promise<Pet[]> {
    const params: Record<string, string | boolean> = {
        sort_by: sortBy,
        sort_order: sortOrder,
        include_inactive: includeInactive
    }
    if (group) params.group = group
    if (search) params.search = search
    if (attribute) params.attribute = attribute
    const response = await api.get('/pets', { params })
    return response.data
}

export async function getGroups(): Promise<string[]> {
    const response = await api.get('/groups')
    return response.data
}

export async function getPetById(id: number): Promise<Pet> {
    const response = await api.get(`/pets/${id}`)
    return response.data
}

export async function createPet(pet: Omit<Pet, 'id'>): Promise<Pet> {
    const response = await api.post('/pets', pet)
    return response.data
}

export async function updatePet(id: number, pet: Partial<Pet>): Promise<Pet> {
    const response = await api.put(`/pets/${id}`, pet)
    return response.data
}

export async function deletePet(id: number): Promise<void> {
    await api.delete(`/pets/${id}`)
}

export async function togglePetActive(id: number): Promise<Pet> {
    const response = await api.patch(`/pets/${id}/toggle-active`)
    return response.data
}

export async function batchActivatePets(): Promise<{ message: string; count: number }> {
    const response = await api.patch('/pets/batch-activate')
    return response.data
}

export async function batchDeactivatePets(): Promise<{ message: string; count: number }> {
    const response = await api.patch('/pets/batch-deactivate')
    return response.data
}

export async function batchUpdateSortOrder(items: { id: number; sort_order: number }[]): Promise<{ message: string; count: number }> {
    const safeItems = items.map(item => ({
        id: Number(item.id),
        sort_order: Number(item.sort_order)
    }))
    const response = await api.put('/pets/sort-order', { items: safeItems })
    return response.data
}

// ======== 公告 API ========

export async function getAnnouncement(): Promise<Announcement> {
    const response = await api.get('/announcement')
    return response.data
}

export async function updateAnnouncement(content: { content: string }): Promise<Announcement> {
    const response = await api.put('/announcement', content)
    return response.data
}

// ======== 分组 API ========

export async function getGroupColors(): Promise<Record<string, string>> {
    const response = await api.get('/group-colors')
    return response.data
}

export async function updateGroupColor(groupName: string, color: string): Promise<{ group_name: string; color: string }> {
    const response = await api.put(`/group-colors/${encodeURIComponent(groupName)}`, { color })
    return response.data
}

export async function renameGroup(groupName: string, newName: string): Promise<{ message: string; old_name: string; new_name: string }> {
    const response = await api.put(`/groups/${encodeURIComponent(groupName)}`, { new_name: newName })
    return response.data
}

export async function deleteGroup(groupName: string, moveTo = '草稿'): Promise<{ message: string; moved: number }> {
    const response = await api.delete(`/groups/${encodeURIComponent(groupName)}`, { params: { move_to: moveTo } })
    return response.data
}

// ======== 管理员账号 API ========

export interface AdminAccount {
    id: number
    username: string
    password: string
    created_at: string
    updated_at: string
}

export async function getAdminAccounts(): Promise<AdminAccount[]> {
    const response = await api.get('/admin/accounts')
    return response.data
}

export async function createAdminAccount(username: string, password: string): Promise<AdminAccount> {
    const response = await api.post('/admin/accounts', { username, password })
    return response.data
}

export async function updateAdminAccount(username: string, password: string): Promise<AdminAccount> {
    const response = await api.put(`/admin/accounts/${encodeURIComponent(username)}`, { password })
    return response.data
}

export async function deleteAdminAccount(username: string): Promise<void> {
    await api.delete(`/admin/accounts/${encodeURIComponent(username)}`)
}

export async function adminLogin(username: string, password: string): Promise<{ success: boolean; token?: string; username: string; message: string }> {
    const response = await api.post('/admin/login', { username, password })
    return response.data
}

// ======== 留言 API ========

export async function getMessages(includeRead: boolean = true): Promise<Message[]> {
    const response = await api.get('/messages', { params: { include_read: includeRead } })
    return response.data
}

export async function getUnreadCount(): Promise<{ count: number }> {
    const response = await api.get('/messages/unread-count')
    return response.data
}

export async function createMessage(nickname: string, content: string, avatar_index: number = 0): Promise<Message> {
    const response = await api.post('/messages', { nickname, content, avatar_index })
    return response.data
}

export async function markMessageRead(messageId: number): Promise<void> {
    await api.put(`/messages/${messageId}/read`)
}

export async function markAllMessagesRead(): Promise<void> {
    await api.put('/messages/read-all')
}

export async function deleteMessage(messageId: number): Promise<void> {
    await api.delete(`/messages/${messageId}`)
}

// ======== 留言回复 API ========

export async function getMessageReplies(messageId: number): Promise<MessageReply[]> {
    const response = await api.get(`/messages/${messageId}/replies`)
    return response.data
}

export async function createMessageReply(messageId: number, content: string, nickname: string = '', avatar_url: string = '', parent_reply_id: number = 0): Promise<MessageReply> {
    const response = await api.post(`/messages/${messageId}/replies`, { content, nickname, avatar_url, parent_reply_id }, {
        headers: { 'x-admin-user': localStorage.getItem('current_admin') || '' }
    })
    return response.data
}

export async function deleteMessageReply(replyId: number): Promise<void> {
    await api.delete(`/messages/replies/${replyId}`)
}

// ======== 图片上传 API ========

export async function uploadImage(file: File): Promise<{ url: string; filename: string }> {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
}

// ======== 留言头像 API ========

export interface AvatarItem {
    id: number
    name: string
    url: string
}

export interface MessageAvatars {
    builtin: AvatarItem[]
    custom: AvatarItem[]
}

export async function getMessageAvatars(): Promise<MessageAvatars> {
    const response = await api.get('/message-avatars')
    return response.data
}

export async function uploadMessageAvatar(file: File, name?: string): Promise<AvatarItem> {
    const formData = new FormData()
    formData.append('file', file)
    if (name) formData.append('name', name)
    const response = await api.post('/message-avatars/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
}

export async function deleteMessageAvatar(avatarId: number): Promise<void> {
    await api.delete(`/message-avatars/${avatarId}`)
}

// ======== 站点配置 API ========

const SITE_CONFIG_CACHE_KEY = 'site_config_cache'

export function getCachedSiteConfig(): Record<string, string> | null {
    try {
        const raw = localStorage.getItem(SITE_CONFIG_CACHE_KEY)
        return raw ? JSON.parse(raw) : null
    } catch {
        return null
    }
}

export async function getSiteConfig(): Promise<Record<string, string>> {
    const response = await api.get('/site-config')
    const data = response.data as Record<string, string>
    try {
        localStorage.setItem(SITE_CONFIG_CACHE_KEY, JSON.stringify(data))
    } catch {}
    return data
}

export async function updateSiteConfig(config: Record<string, string>): Promise<void> {
    await api.put('/site-config', config)
}

// ======== 界面背景替换 API ========

export async function replaceHeaderBg(file: File): Promise<{ message: string; url: string }> {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/interface-bg/replace-header', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
}

export async function replaceAnnouncementBg(file: File): Promise<{ message: string; url: string }> {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/interface-bg/replace-announcement', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
}

// ======== 常量 ========

export const IMAGE_BASE_URL = '/images'
