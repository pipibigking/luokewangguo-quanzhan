<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, watch, computed, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPets, getGroups, createPet, updatePet, deletePet, togglePetActive, batchActivatePets, batchDeactivatePets, batchUpdateSortOrder, uploadImage } from '@/api'
import Sortable from 'sortablejs'
import type { Pet } from '@/types'
import { getGroupColor as getGroupColorUtil, saveGroupColor, initGroupColors } from '@/utils/constants/groupColors'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'
import AppIcon from '@/components/ui/AppIcon.vue'
import AppSelect from '@/components/ui/AppSelect.vue'

const route = useRoute()
const router = useRouter()

const ATTRIBUTES = ['普通', '草', '火', '水', '光', '地', '冰', '龙', '电', '毒', '虫', '武', '翼', '萌', '幽', '恶', '机械', '幻']

// 移动端检测
const isMobile = ref(false)
const mobileMediaQuery = window.matchMedia('(max-width: 768px)')
isMobile.value = mobileMediaQuery.matches
function onMobileChange(e: MediaQueryListEvent) {
    isMobile.value = e.matches
}
mobileMediaQuery.addEventListener('change', onMobileChange)

const toastMsg = ref('')
const toastType = ref<'success' | 'error'>('success')
let toastTimer: number | null = null

function showToast(msg: string, type: 'success' | 'error' = 'success') {
    toastMsg.value = msg
    toastType.value = type
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = window.setTimeout(() => { toastMsg.value = '' }, 3000)
}

function getFullUrl(url: string): string {
    if (!url) return ''
    if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('/')) return url
    return '/' + url
}

interface PetFormData {
    name: string
    group: string
    image_url: string
    price: number
    attributes: string[]
    description: string
    stage: string
    season: string
    dex_number: string
    category: string
    is_active: boolean
    is_custom_group: boolean
    custom_group: string
    custom_group_color: string
    // 外观
    portrait_url: string
    egg_image: string
    // 战斗
    stats: Record<string, number>
    height_weight: string
    egg_group: string
    trait_name: string
    trait_desc: string
    trait_icon: string
    // 获取
    star_value: number
    review_price: number
    source_url: string
}

const emptyStats = (): Record<string, number> => ({ hp: 0, atk: 0, matk: 0, def: 0, mdef: 0, spd: 0 })

const emptyForm = (): PetFormData => ({
    name: '',
    group: '',
    image_url: '',
    price: 0,
    attributes: [],
    description: '',
    stage: 'I阶段',
    season: '',
    dex_number: '',
    category: '普通精灵',
    is_active: true,
    is_custom_group: false,
    custom_group: '',
    custom_group_color: '#6366F1',
    portrait_url: '',
    egg_image: '',
    stats: emptyStats(),
    height_weight: '',
    egg_group: '',
    trait_name: '',
    trait_desc: '',
    trait_icon: '',
    star_value: 0,
    review_price: 0,
    source_url: ''
})

const stageOptions = ['I阶段', 'II阶段', 'III阶段', '首领化']

// 精灵类型 → 专属字段区块（不同类型填写方式不同）
const CATEGORIES = ['普通精灵', '传说精灵', '战令精灵', '奇遇精灵', '活动精灵']
const CATEGORY_META: Record<string, { hint: string; combat: boolean; appearance: boolean; obtain: boolean; extra: string }> = {
    '普通精灵': { hint: '常规精灵：建议补全种族值、特性、蛋组，详情页展示最完整', combat: true, appearance: true, obtain: true, extra: '' },
    '传说精灵': { hint: '传说精灵：建议补全星光值与洛克贝，突出稀有度', combat: true, appearance: true, obtain: true, extra: 'star' },
    '战令精灵': { hint: '战令精灵：记得填写战令期数（赛季），否则首页赛季筛选看不到它', combat: true, appearance: true, obtain: true, extra: 'season' },
    '奇遇精灵': { hint: '奇遇精灵：建议填写获取来源链接，方便玩家查证', combat: true, appearance: true, obtain: true, extra: 'source' },
    '活动精灵': { hint: '活动精灵：通常只填基础信息 + 活动赛季/来源，战斗数据可后补', combat: false, appearance: false, obtain: true, extra: 'season' }
}

const categoryMeta = computed(() => CATEGORY_META[formData.category] || CATEGORY_META['普通精灵'])
const statTotal = computed(() =>
    ['hp', 'atk', 'matk', 'def', 'mdef', 'spd'].reduce((sum, k) => sum + (Number(formData.stats[k]) || 0), 0)
)

const groupOptions = computed(() => groups.value.map(g => ({ value: g, label: g, color: getGroupColorUtil(g) })))
const stageSelectOptions = computed(() => stageOptions.map(s => ({ value: s, label: s })))
const seasonFilterOptions = computed(() => {
    const set = new Set<string>()
    pets.value.forEach(p => {
        const season = (p.season || '').trim()
        if (season && season.toLowerCase() !== 'none') set.add(season)
    })
    const list = Array.from(set).sort((a, b) => {
        const na = Number(a.replace(/\D/g, ''))
        const nb = Number(b.replace(/\D/g, ''))
        if (!Number.isNaN(na) && !Number.isNaN(nb) && na !== nb) return na - nb
        return a.localeCompare(b, 'zh-CN')
    })
    return [{ value: '', label: '全部赛季' }, ...list.map(s => ({ value: s, label: s }))]
})
const categoryFilterOptions = computed(() => [
    { value: '', label: '全部类型' },
    ...CATEGORIES.map(c => ({ value: c, label: c }))
])
const formGroupOptions = computed(() => [
    ...groupOptions.value,
    { value: '__custom__', label: '＋ 自定义分组' }
])

function setFormGroup(value: string | null) {
    const v = value || ''
    if (v === '__custom__') {
        formData.is_custom_group = true
        formData.group = ''
        return
    }
    formData.is_custom_group = false
    formData.group = v
    formData.custom_group = ''
}

const pets = ref<Pet[]>([])
const groups = ref<string[]>([])
const loading = ref(true)
const error = ref('')
const searchKeyword = ref('')
const filterAttribute = ref<string | null>(null)
const filterSeason = ref<string | null>(null)
const filterCategory = ref<string | null>(null)

const showFormModal = ref(false)
const showDeleteConfirm = ref(false)
const formTitle = ref('添加精灵')
const formData = reactive<PetFormData>(emptyForm())
const editingPetId = ref<number | null>(null)
const deletingPet = ref<Pet | null>(null)
const formSubmitting = ref(false)
const deleteSubmitting = ref(false)
const batchActiveSubmitting = ref(false)

// 内联编辑价格相关

// 图片上传相关
const uploading = ref(false)
const uploadProgress = ref('')
const isDragOver = ref(false)

// ═════════════════════════════════════════════════
//  拖拽排序 — SortableJS（鼠标 + 触屏统一实现）
// ═════════════════════════════════════════════════
let sortableInstance: Sortable | null = null
let sortSaving = false

function initDragSort() {
    nextTick(() => {
        const tbody = document.querySelector('.pet-table tbody') as HTMLElement | null
        if (!tbody) return
        sortableInstance?.destroy()
        sortableInstance = Sortable.create(tbody, {
            handle: '.drag-handle',
            animation: 200,
            easing: 'cubic-bezier(0.22, 0.8, 0.3, 1)',
            ghostClass: 'drag-ghost',
            chosenClass: 'drag-chosen',
            dragClass: 'drag-dragging',
            // 表格行使用浏览器原生拖拽，ghost 行渲染更稳定
            forceFallback: false,
            fallbackTolerance: 4,
            swapThreshold: 0.65,
            onEnd(evt) {
                const from = evt.oldIndex
                const to = evt.newIndex
                if (from === undefined || to === undefined || from === to) return
                reorderByVisible(from, to)
            }
        })
    })
}

function reorderByVisible(from: number, to: number) {
    if (sortSaving) return
    const visible = filteredPets.value
    if (from < 0 || to < 0 || from >= visible.length || to >= visible.length) return

    // 拖拽后强制切回默认排序，让新顺序立即生效
    if (sortBy.value !== 'sort_order' || sortOrder.value !== 'asc') {
        sortBy.value = 'sort_order'
        sortOrder.value = 'asc'
        defaultSortActive.value = true
    }

    const reordered = [...visible]
    const [moved] = reordered.splice(from, 1)
    reordered.splice(to, 0, moved)

    const visibleIds = new Set(reordered.map(p => p.id))
    const newPets: Pet[] = []
    let vi = 0
    for (const p of pets.value) {
        if (visibleIds.has(p.id)) {
            newPets.push({ ...reordered[vi] })
            vi++
        } else {
            newPets.push({ ...p })
        }
    }
    newPets.forEach((p, idx) => { p.sort_order = idx + 1 })
    pets.value = newPets

    saveSortOrder(newPets)
}

async function saveSortOrder(newPets: Pet[]) {
    const items = newPets.map((p, i) => ({ id: p.id, sort_order: i + 1 }))
    sortSaving = true
    try {
        await batchUpdateSortOrder(items)
        showToast('排序已保存', 'success')
    } catch (err) {
        console.error('[拖拽] 保存失败:', err)
        showToast('排序保存失败，已恢复原顺序', 'error')
        await loadPets()
    } finally {
        sortSaving = false
    }
}

// 分组改名相关

// 草稿箱筛选
const showDraftOnly = ref(false)

const sortBy = ref('sort_order')
const sortOrder = ref<'asc' | 'desc'>('asc')
const defaultSortActive = ref(true)

function applyDefaultSort() {
    sortBy.value = 'sort_order'
    sortOrder.value = 'asc'
    defaultSortActive.value = true
}

function toggleSortBy(field: string) {
    if (sortBy.value === field) {
        sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
    } else {
        sortBy.value = field
        sortOrder.value = 'asc'
    }
    defaultSortActive.value = sortBy.value === 'sort_order' && sortOrder.value === 'asc'
}

// 监听路由查询参数，支持侧边栏草稿箱导航
watch(() => route.query.draft, (val) => {
    showDraftOnly.value = val === '1'
}, { immediate: true })

let searchTimer: number | null = null
const debouncedSearch = ref('')

function handleSearchInput(e: Event) {
    const target = e.target as HTMLInputElement
    searchKeyword.value = target.value
    if (searchTimer) clearTimeout(searchTimer)
    searchTimer = window.setTimeout(() => {
        debouncedSearch.value = target.value
    }, 300)
}

const getGroupColor = (group: string) => {
    return getGroupColorUtil(group)
}

const PRESET_COLORS = [
    '#6366F1', '#8B5CF6', '#EC4899', '#F97316',
    '#10B981', '#06B6D4', '#3B82F6', '#EAB308',
    '#EF4444', '#14B8A6', '#F43F5E', '#6366F1',
    '#84CC16', '#A855F7', '#0EA5E9', '#F59E0B'
]

const filteredPets = computed(() => {
    let result = [...pets.value]
    if (debouncedSearch.value) {
        const s = debouncedSearch.value.toLowerCase()
        result = result.filter(p => p.name.toLowerCase().includes(s))
    }
    if (filterSeason.value) {
        result = result.filter(p => (p.season || '') === filterSeason.value)
    }
    if (filterCategory.value) {
        result = result.filter(p => (p.category || '普通精灵') === filterCategory.value)
    }
    if (filterAttribute.value) {
        result = result.filter(p => p.attributes.includes(filterAttribute.value!))
    }
    if (showDraftOnly.value) {
        result = result.filter(p => p.group === '草稿' && !p.is_active)
    } else {
        result = result.filter(p => !(p.group === '草稿' && !p.is_active))
    }
    result.sort((a, b) => {
        let va: number, vb: number
        if (sortBy.value === 'stats') {
            va = Number(a.stats?.total || 0)
            vb = Number(b.stats?.total || 0)
        } else if (sortBy.value === 'sort_order') {
            va = a.sort_order
            vb = b.sort_order
        } else {
            va = a.id
            vb = b.id
        }
        return sortOrder.value === 'asc' ? va - vb : vb - va
    })
    return result
})

const effectiveGroup = computed(() => {
    if (formData.is_custom_group && formData.custom_group.trim()) {
        return formData.custom_group.trim()
    }
    return formData.group
})

async function loadPets() {
    loading.value = true
    error.value = ''
    try {
        const data = await getPets(undefined, undefined, sortBy.value, sortOrder.value, undefined, true)
        pets.value = data
    } catch (err) {
        error.value = '加载精灵数据失败，请检查后端服务'
        showToast('加载精灵列表失败', 'error')
        console.error(err)
    } finally {
        loading.value = false
    }
}

async function loadGroups() {
    try {
        const data = await getGroups()
        groups.value = data
    } catch (err) {
        console.error('加载分组失败:', err)
    }
}

function fillExtraFields(pet: Pet) {
    formData.portrait_url = pet.portrait_url || ''
    formData.egg_image = pet.egg_image || ''
    formData.stats = { ...emptyStats(), ...(pet.stats || {}) }
    formData.height_weight = pet.height_weight || ''
    formData.egg_group = pet.egg_group || ''
    formData.trait_name = pet.trait_name || ''
    formData.trait_desc = pet.trait_desc || ''
    formData.trait_icon = pet.trait_icon || ''
    formData.star_value = pet.star_value || 0
    formData.review_price = pet.review_price || 0
    formData.source_url = pet.source_url || ''
}

function openAddModal() {
    editingPetId.value = null
    formTitle.value = showDraftOnly.value ? '新建草稿' : '添加精灵'
    Object.assign(formData, emptyForm())
    if (showDraftOnly.value) {
        formData.group = ''
        formData.is_custom_group = false
        formData.is_active = false
    }
    showFormModal.value = true
}

function openEditModal(pet: Pet) {
    editingPetId.value = pet.id
    formTitle.value = '编辑精灵'
    const isCustom = !groups.value.includes(pet.group) && !!pet.group
    formData.name = pet.name
    formData.image_url = pet.image_url
    formData.price = pet.price
    formData.attributes = [...pet.attributes]
    formData.description = pet.description
    formData.stage = pet.stage || 'I阶段'
    formData.season = pet.season || ''
    formData.dex_number = pet.dex_number || ''
    formData.category = pet.category || '普通精灵'
    formData.is_active = pet.is_active
    formData.is_custom_group = isCustom
    formData.custom_group = isCustom ? pet.group : ''
    formData.group = isCustom ? '' : pet.group
    formData.custom_group_color = getGroupColorUtil(pet.group)
    fillExtraFields(pet)
    showFormModal.value = true
}

function completeDraft(pet: Pet) {
    editingPetId.value = pet.id
    formTitle.value = '完成精灵'
    formData.name = pet.name
    formData.image_url = pet.image_url
    formData.price = pet.price || 0
    formData.attributes = pet.attributes ? [...pet.attributes] : []
    formData.description = pet.description || ''
    formData.stage = pet.stage || 'I阶段'
    formData.season = pet.season || ''
    formData.dex_number = pet.dex_number || ''
    formData.category = pet.category || '普通精灵'
    formData.is_active = true
    formData.is_custom_group = false
    formData.custom_group = ''
    formData.group = pet.group !== '草稿' ? pet.group : ''
    formData.custom_group_color = '#6366F1'
    fillExtraFields(pet)
    showFormModal.value = true
}

function closeFormModal() {
    showFormModal.value = false
}

const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
const MAX_IMAGE_SIZE = 5 * 1024 * 1024

function extractNameFromFile(file: File): string {
    const name = file.name
    const lastDotIndex = name.lastIndexOf('.')
    return lastDotIndex > 0 ? name.slice(0, lastDotIndex) : name
}

async function processFileUpload(file: File) {
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
        showToast('仅支持 JPG、PNG、GIF、WebP 格式', 'error')
        return
    }

    if (file.size > MAX_IMAGE_SIZE) {
        showToast('图片大小不能超过 5MB', 'error')
        return
    }

    uploading.value = true
    uploadProgress.value = '上传中...'
    try {
        const result = await uploadImage(file)
        formData.image_url = result.url
        if (!formData.name.trim()) {
            formData.name = extractNameFromFile(file)
        }
        uploadProgress.value = '上传完成'
        showToast('图片上传成功', 'success')
    } catch (err) {
        console.error('上传失败:', err)
        showToast('图片上传失败', 'error')
        uploadProgress.value = ''
    } finally {
        uploading.value = false
        setTimeout(() => { uploadProgress.value = '' }, 2000)
    }
}

async function handleFileSelect(e: Event) {
    const input = e.target as HTMLInputElement
    const file = input.files?.[0]
    if (!file) return
    await processFileUpload(file)
    input.value = ''
}

function handleDragOver(e: DragEvent) {
    e.preventDefault()
    e.stopPropagation()
    isDragOver.value = true
}

function handleDragLeave(e: DragEvent) {
    e.preventDefault()
    e.stopPropagation()
    isDragOver.value = false
}

async function handleDrop(e: DragEvent) {
    e.preventDefault()
    e.stopPropagation()
    isDragOver.value = false
    const file = e.dataTransfer?.files?.[0]
    if (!file) return
    await processFileUpload(file)
}

// ═════════════════════════════════════════════════
//  批量导入 — 拖入文件夹 / 多选图片，一键添加精灵
// ═════════════════════════════════════════════════

interface BatchImportItem {
    uid: number
    file: File
    previewUrl: string
    name: string
    group: string
    attributes: string[]
    price: number
    stage: string
    is_active: boolean
    status: 'pending' | 'uploading' | 'saving' | 'done' | 'error'
    error: string
    matched: boolean
}

const showBatchModal = ref(false)
const batchItems = ref<BatchImportItem[]>([])
const batchDragOver = ref(false)
const batchSubmitting = ref(false)
const batchProgress = reactive({ done: 0, total: 0 })
const expandedAttrUid = ref<number | null>(null)
const batchDefaultGroup = ref('')
const batchDefaultStage = ref('I阶段')
const batchDefaultPrice = ref(0)
let batchUidSeed = 0

const importGroupOptions = computed(() => groups.value.filter(g => g !== '草稿'))

// 已有精灵名称 → 属性映射，用于按名字自动带出属性/分组/价格/阶段
const petsByName = computed(() => {
    const map = new Map<string, Pet>()
    for (const p of pets.value) {
        if (!map.has(p.name)) map.set(p.name, p)
    }
    return map
})

function isImageFile(file: File): boolean {
    if (ALLOWED_IMAGE_TYPES.includes(file.type)) return true
    return /\.(jpe?g|png|gif|webp)$/i.test(file.name)
}

function createBatchItem(file: File): BatchImportItem {
    const name = extractNameFromFile(file)
    const existing = petsByName.value.get(name)
    return {
        uid: ++batchUidSeed,
        file,
        previewUrl: URL.createObjectURL(file),
        name,
        group: existing && existing.group !== '草稿'
            ? existing.group
            : (batchDefaultGroup.value || importGroupOptions.value[0] || ''),
        attributes: existing ? [...existing.attributes] : [],
        price: existing ? existing.price : batchDefaultPrice.value,
        stage: existing?.stage || batchDefaultStage.value,
        is_active: true,
        status: 'pending',
        error: '',
        matched: !!existing
    }
}

function addBatchFiles(files: File[]) {
    const images = files.filter(isImageFile)
    const skipped = files.length - images.length
    if (skipped > 0) showToast(`已忽略 ${skipped} 个非图片文件`, 'error')
    if (!images.length) return
    const items = images.map(createBatchItem)
    batchItems.value.push(...items)
    batchDefaultGroup.value = batchDefaultGroup.value || items[0].group
    showBatchModal.value = true
    showToast(`已加入 ${items.length} 张图片，可继续拖入或直接添加`, 'success')
}

function openBatchModal() {
    showBatchModal.value = true
}

function closeBatchModal() {
    if (batchSubmitting.value) return
    showBatchModal.value = false
    batchItems.value.forEach(item => URL.revokeObjectURL(item.previewUrl))
    batchItems.value = []
    expandedAttrUid.value = null
}

function removeBatchItem(item: BatchImportItem) {
    if (batchSubmitting.value) return
    URL.revokeObjectURL(item.previewUrl)
    batchItems.value = batchItems.value.filter(i => i.uid !== item.uid)
    if (expandedAttrUid.value === item.uid) expandedAttrUid.value = null
}

function clearBatchItems() {
    if (batchSubmitting.value) return
    batchItems.value.forEach(item => URL.revokeObjectURL(item.previewUrl))
    batchItems.value = []
    expandedAttrUid.value = null
}

function handleBatchFileSelect(e: Event) {
    const input = e.target as HTMLInputElement
    const files = Array.from(input.files || [])
    if (files.length) addBatchFiles(files)
    input.value = ''
}

function handleBatchDrop(e: DragEvent) {
    e.preventDefault()
    e.stopPropagation()
    batchDragOver.value = false
    collectFilesFromDataTransfer(e.dataTransfer).then(files => addBatchFiles(files))
}

// 递归读取拖入的文件夹（DataTransferItem 必须在同步阶段取 entry）
function collectFilesFromDataTransfer(dt: DataTransfer | null): Promise<File[]> {
    if (!dt) return Promise.resolve([])
    const entries: any[] = []
    if (dt.items && dt.items.length) {
        for (const item of Array.from(dt.items)) {
            if (item.kind !== 'file') continue
            const entry = (item as any).webkitGetAsEntry?.()
            if (entry) entries.push(entry)
        }
    }
    if (!entries.length) return Promise.resolve(Array.from(dt.files || []))

    const files: File[] = []
    async function walk(entry: any): Promise<void> {
        if (entry.isFile) {
            await new Promise<void>(resolve => {
                entry.file((f: File) => { files.push(f); resolve() }, () => resolve())
            })
        } else if (entry.isDirectory) {
            const reader = entry.createReader()
            const readAll = () => new Promise<any[]>(resolve => {
                reader.readEntries((res: any[]) => resolve(res), () => resolve([]))
            })
            let batch = await readAll()
            while (batch.length) {
                for (const child of batch) await walk(child)
                batch = await readAll()
            }
        }
    }
    return (async () => {
        for (const entry of entries) await walk(entry)
        return files
    })()
}

function toggleItemAttribute(item: BatchImportItem, attr: string) {
    const idx = item.attributes.indexOf(attr)
    if (idx >= 0) item.attributes.splice(idx, 1)
    else item.attributes.push(attr)
}

function applyBatchDefaults() {
    batchItems.value.forEach(item => {
        if (batchDefaultGroup.value) item.group = batchDefaultGroup.value
        item.stage = batchDefaultStage.value
        item.price = batchDefaultPrice.value
    })
    showToast('已将默认值应用到全部图片', 'success')
}

function rematchBatchByNames() {
    let count = 0
    batchItems.value.forEach(item => {
        const existing = petsByName.value.get(item.name.trim())
        if (!existing) {
            item.matched = false
            return
        }
        item.matched = true
        item.attributes = [...existing.attributes]
        item.price = existing.price
        item.stage = existing.stage || item.stage
        if (existing.group !== '草稿') item.group = existing.group
        count++
    })
    showToast(count ? `已按名字匹配到 ${count} 只已有精灵` : '没有匹配到同名精灵', count ? 'success' : 'error')
}

const batchValidCount = computed(() =>
    batchItems.value.filter(i => i.name.trim() && i.group && i.status !== 'done').length
)

async function submitBatchImport() {
    if (batchSubmitting.value) return
    const pending = batchItems.value.filter(i => i.status !== 'done')
    if (!pending.length) {
        showToast('没有待添加的图片', 'error')
        return
    }
    const invalid = pending.filter(i => !i.name.trim() || !i.group)
    if (invalid.length) {
        showToast(`有 ${invalid.length} 行未填写名称或分组`, 'error')
        return
    }

    batchSubmitting.value = true
    batchProgress.total = pending.length
    batchProgress.done = 0
    let ok = 0
    let fail = 0

    for (const item of pending) {
        item.status = 'uploading'
        item.error = ''
        try {
            const uploaded = await uploadImage(item.file)
            item.status = 'saving'
            await createPet({
                name: item.name.trim(),
                group: item.group,
                image_url: uploaded.url,
                price: Number(item.price) || 0,
                attributes: [...item.attributes],
                description: '',
                stage: item.stage,
                is_active: item.is_active,
                sort_order: 0
            } as any)
            item.status = 'done'
            ok++
        } catch (err) {
            item.status = 'error'
            item.error = '添加失败'
            fail++
        }
        batchProgress.done++
    }

    batchSubmitting.value = false
    showToast(`批量导入完成：成功 ${ok} 只${fail ? `，失败 ${fail} 只` : ''}`, fail ? 'error' : 'success')
    await loadPets()
    await loadGroups()
    if (!fail) closeBatchModal()
}

// ── 整页拖入 ──
const pageDragOver = ref(false)
let pageDragDepth = 0

function isModalOpen(): boolean {
    return showBatchModal.value || showFormModal.value || showDeleteConfirm.value
}

function hasDraggedFiles(e: DragEvent): boolean {
    return !!e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files')
}

function handlePageDragEnter(e: DragEvent) {
    if (isModalOpen() || !hasDraggedFiles(e) || batchSubmitting.value) return
    pageDragDepth++
    pageDragOver.value = true
}

function handlePageDragOver(e: DragEvent) {
    if (isModalOpen() || !hasDraggedFiles(e)) return
    e.preventDefault()
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'
}

function handlePageDragLeave(e: DragEvent) {
    if (isModalOpen() || !hasDraggedFiles(e)) return
    pageDragDepth--
    if (pageDragDepth <= 0) {
        pageDragDepth = 0
        pageDragOver.value = false
    }
}

async function handlePageDrop(e: DragEvent) {
    e.preventDefault()
    pageDragDepth = 0
    pageDragOver.value = false
    if (isModalOpen() || batchSubmitting.value) return
    const files = await collectFilesFromDataTransfer(e.dataTransfer)
    if (files.length) addBatchFiles(files)
}

async function handleFormSubmit() {
    if (!formData.name.trim()) return
    if (!formData.image_url.trim()) return
    const group = effectiveGroup.value
    if (!group) return

    formSubmitting.value = true
    try {
        const payload = {
            name: formData.name.trim(),
            group,
            image_url: formData.image_url.trim(),
            price: formData.price,
            attributes: formData.attributes,
            description: formData.description.trim(),
            stage: formData.stage,
            season: formData.season.trim(),
            dex_number: formData.dex_number.trim(),
            category: formData.category,
            is_active: formData.is_active,
            portrait_url: formData.portrait_url.trim(),
            egg_image: formData.egg_image.trim(),
            source_url: formData.source_url.trim(),
            stats: { ...formData.stats, total: statTotal.value },
            height_weight: formData.height_weight.trim(),
            egg_group: formData.egg_group.trim(),
            trait_name: formData.trait_name.trim(),
            trait_desc: formData.trait_desc.trim(),
            trait_icon: formData.trait_icon.trim(),
            star_value: formData.star_value,
            review_price: formData.review_price
        }

        if (editingPetId.value) {
            await updatePet(editingPetId.value, payload as any)
            showToast('精灵更新成功', 'success')
        } else {
            await createPet({ ...payload, sort_order: 0 } as any)
            showToast('精灵添加成功', 'success')
        }
        if (formData.is_custom_group) {
            saveGroupColor(group, formData.custom_group_color)
        }
        closeFormModal()
        await loadPets()
        await loadGroups()
    } catch (err) {
        showToast(editingPetId.value ? '更新精灵失败' : '添加精灵失败', 'error')
        console.error('保存精灵失败:', err)
    } finally {
        formSubmitting.value = false
    }
}

async function handleSaveDraft() {
    if (!formData.name.trim()) return

    formSubmitting.value = true
    const draftGroup = '草稿'
    try {
        if (editingPetId.value) {
            const payload: Record<string, unknown> = {
                name: formData.name.trim(),
                group: draftGroup,
                is_active: false,
                image_url: formData.image_url.trim() || ''
            }
            if (formData.price !== undefined) payload.price = formData.price
            if (formData.attributes.length) payload.attributes = formData.attributes
            if (formData.description.trim()) payload.description = formData.description.trim()
            if (formData.stage) payload.stage = formData.stage
            if (formData.season.trim()) payload.season = formData.season.trim()
            if (formData.dex_number.trim()) payload.dex_number = formData.dex_number.trim()
            payload.category = formData.category
            payload.stats = { ...formData.stats, total: statTotal.value }
            if (formData.portrait_url.trim()) payload.portrait_url = formData.portrait_url.trim()
            if (formData.egg_image.trim()) payload.egg_image = formData.egg_image.trim()
            if (formData.source_url.trim()) payload.source_url = formData.source_url.trim()
            if (formData.height_weight.trim()) payload.height_weight = formData.height_weight.trim()
            if (formData.egg_group.trim()) payload.egg_group = formData.egg_group.trim()
            if (formData.trait_name.trim()) payload.trait_name = formData.trait_name.trim()
            if (formData.trait_desc.trim()) payload.trait_desc = formData.trait_desc.trim()
            if (formData.trait_icon.trim()) payload.trait_icon = formData.trait_icon.trim()
            if (formData.star_value) payload.star_value = formData.star_value
            if (formData.review_price) payload.review_price = formData.review_price

            await updatePet(editingPetId.value, payload as Partial<Pet>)
            showToast('精灵已存为草稿', 'success')
        } else {
            const payload = {
                name: formData.name.trim(),
                group: draftGroup,
                image_url: formData.image_url.trim() || '',
                price: formData.price || 0,
                attributes: formData.attributes,
                description: formData.description.trim() || '',
                stage: formData.stage,
                season: formData.season.trim(),
                dex_number: formData.dex_number.trim(),
                category: formData.category,
                is_active: false,
                portrait_url: formData.portrait_url.trim(),
                egg_image: formData.egg_image.trim(),
                source_url: formData.source_url.trim(),
                stats: { ...formData.stats, total: statTotal.value },
                height_weight: formData.height_weight.trim(),
                egg_group: formData.egg_group.trim(),
                trait_name: formData.trait_name.trim(),
                trait_desc: formData.trait_desc.trim(),
                trait_icon: formData.trait_icon.trim(),
                star_value: formData.star_value,
                review_price: formData.review_price
            }
            await createPet(payload as Parameters<typeof createPet>[0])
            showToast('精灵草稿已保存', 'success')
        }
        if (formData.is_custom_group && effectiveGroup.value) {
            saveGroupColor(effectiveGroup.value, formData.custom_group_color)
        }
        closeFormModal()
        await loadPets()
        await loadGroups()
    } catch (err) {
        showToast('保存草稿失败', 'error')
        console.error('保存草稿失败:', err)
    } finally {
        formSubmitting.value = false
    }
}

function confirmDelete(pet: Pet) {
    deletingPet.value = pet
    showDeleteConfirm.value = true
}

function closeDeleteConfirm() {
    showDeleteConfirm.value = false
    deletingPet.value = null
}

async function handleDelete() {
    if (!deletingPet.value) return
    deleteSubmitting.value = true
    try {
        await deletePet(deletingPet.value.id)
        showToast('精灵已删除', 'success')
        closeDeleteConfirm()
        await loadPets()
        await loadGroups()
    } catch (err) {
        showToast('删除精灵失败', 'error')
        console.error('删除精灵失败:', err)
    } finally {
        deleteSubmitting.value = false
    }
}

async function handleToggleActive(pet: Pet) {
    try {
        await togglePetActive(pet.id)
        showToast(pet.is_active ? '精灵已下架' : '精灵已上架', 'success')
        await loadPets()
    } catch (err) {
        showToast('切换状态失败', 'error')
        console.error('切换状态失败:', err)
    }
}

async function moveToDraft(pet: Pet) {
    try {
        await updatePet(pet.id, { is_active: false, group: '草稿' } as any)
        showToast('已移至草稿箱', 'success')
        await loadPets()
        await loadGroups()
    } catch (err) {
        showToast('移至草稿箱失败', 'error')
        console.error('移至草稿箱失败:', err)
    }
}

async function handleBatchActivate() {
    batchActiveSubmitting.value = true
    try {
        const result = await batchActivatePets()
        showToast(result.message, 'success')
        await loadPets()
    } catch (err) {
        showToast('批量上架失败', 'error')
        console.error('批量上架失败:', err)
    } finally {
        batchActiveSubmitting.value = false
    }
}

async function handleBatchDeactivate() {
    batchActiveSubmitting.value = true
    try {
        const result = await batchDeactivatePets()
        showToast(result.message, 'success')
        await loadPets()
    } catch (err) {
        showToast('批量下架失败', 'error')
        console.error('批量下架失败:', err)
    } finally {
        batchActiveSubmitting.value = false
    }
}

function toggleAttribute(attr: string) {
    const idx = formData.attributes.indexOf(attr)
    if (idx >= 0) {
        formData.attributes.splice(idx, 1)
    } else {
        formData.attributes.push(attr)
    }
}

watch(debouncedSearch, () => {}, { flush: 'post' })
watch(filteredPets, () => { initDragSort() }, { flush: 'post' })

onMounted(async () => {
    await initGroupColors()
    loadPets()
    loadGroups()
    initDragSort()
})

onUnmounted(() => {
    mobileMediaQuery.removeEventListener('change', onMobileChange)
    sortableInstance?.destroy()
    sortableInstance = null
})
</script>

<template>
    <div
        class="pet-manage-page"
        :class="{ 'draft-mode': showDraftOnly }"
        @dragenter="handlePageDragEnter"
        @dragover="handlePageDragOver"
        @dragleave="handlePageDragLeave"
        @drop="handlePageDrop"
    >
        <!-- 整页拖入提示 -->
        <div v-if="pageDragOver" class="page-drop-mask">
            <div class="page-drop-card">
                <div class="page-drop-icon"><AppIcon name="folder-open" :size="44" /></div>
                <div class="page-drop-title">释放即可批量导入精灵</div>
                <div class="page-drop-hint">支持直接拖入整个文件夹，脚本会自动读取其中的图片</div>
            </div>
        </div>

        <!-- Toast 提示 -->
        <div v-if="toastMsg" class="toast" :class="toastType">{{ toastMsg }}</div>

        <div class="page-header">
            <h2 class="page-title">
                {{ showDraftOnly ? '草稿箱' : '精灵管理' }}
            </h2>
            <p v-if="showDraftOnly" class="page-subtitle">管理尚未完善的精灵草稿</p>
            <div class="header-actions" v-if="!showDraftOnly">
                <span class="total-count-badge">共记录 {{ pets.length }} 只精灵</span>
                <button class="btn-add" @click="openBatchModal">
                    <span class="btn-add-icon"><AppIcon name="package" :size="18" /></span>
                    批量导入
                </button>
                <button class="btn-add" @click="openAddModal">
                    <span class="btn-add-icon">+</span>
                    添加精灵
                </button>
                <button
                    class="btn-batch btn-batch-on"
                    :disabled="batchActiveSubmitting"
                    @click="handleBatchActivate"
                >
                    <AppIcon name="upload" :size="16" /> 一键上架
                </button>
                <button
                    class="btn-batch btn-batch-off"
                    :disabled="batchActiveSubmitting"
                    @click="handleBatchDeactivate"
                >
                    <AppIcon name="download" :size="16" /> 一键下架
                </button>
            </div>
            <div class="header-actions" v-else>
                <button class="btn-back-pets" @click="router.push({ path: '/admin/pets' })">
                    <AppIcon name="arrow-left" :size="14" /> 精灵管理
                </button>
                <button class="btn-add btn-draft-add" @click="openAddModal">
                    <span class="btn-add-icon">+</span>
                    新建草稿
                </button>
                <span class="draft-count-badge">
                    <AppIcon name="clipboard" :size="14" /> 共 {{ filteredPets.length }} 只草稿
                </span>
            </div>
        </div>

        <div class="filter-bar" :class="{ 'filter-bar-draft': showDraftOnly }">
            <div class="search-box">
                <span class="search-icon"><AppIcon name="search" :size="16" /></span>
                <input
                    type="text"
                    :value="searchKeyword"
                    @input="handleSearchInput"
                    :placeholder="showDraftOnly ? '搜索草稿名称...' : '搜索精灵名称...'"
                    class="search-input"
                />
            </div>

            <div class="filter-group" v-if="!showDraftOnly">
                <span class="filter-label">赛季</span>
                <AppSelect
                    class="filter-group-select"
                    size="sm"
                    :model-value="filterSeason || ''"
                    :options="seasonFilterOptions"
                    @update:model-value="filterSeason = $event || null"
                />
            </div>

            <div class="filter-group" v-if="!showDraftOnly">
                <span class="filter-label">类型</span>
                <AppSelect
                    class="filter-group-select"
                    size="sm"
                    :model-value="filterCategory || ''"
                    :options="categoryFilterOptions"
                    @update:model-value="filterCategory = $event || null"
                />
            </div>

            <div class="filter-attributes" v-if="!showDraftOnly">
                <span class="filter-label">属性</span>
                <div class="attribute-buttons">
                    <button
                        class="attr-btn"
                        :class="{ active: !filterAttribute }"
                        @click="filterAttribute = null"
                    >
                        全部
                    </button>
                    <button
                        v-for="attr in ATTRIBUTES"
                        :key="attr"
                        class="attr-btn attr-icon-btn"
                        :class="{ active: filterAttribute === attr }"
                        :title="attr + '系'"
                        @click="filterAttribute = filterAttribute === attr ? null : attr"
                    >
                        <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-icon-img" />
                    </button>
                </div>
            </div>

            <button class="btn-refresh" @click="loadPets">
                <span class="refresh-icon"><AppIcon name="refresh" :size="14" /></span>
                刷新
            </button>

            <div class="sort-buttons">
                <button
                    class="btn-sort"
                    :class="{ active: defaultSortActive }"
                    @click="applyDefaultSort"
                    title="按默认顺序排列"
                >
                    <AppIcon name="clipboard" :size="14" /> 默认排序
                </button>
                <button
                    class="btn-sort"
                    :class="{ active: sortBy === 'id' }"
                    @click="toggleSortBy('id')"
                    :title="'按ID' + (sortBy === 'id' ? (sortOrder === 'asc' ? '升序' : '降序') : '排序')"
                >
                    <AppIcon name="hash" :size="14" /> ID{{ sortBy === 'id' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
                </button>
                <button
                    class="btn-sort"
                    :class="{ active: sortBy === 'stats' }"
                    @click="toggleSortBy('stats')"
                    :title="'按种族值' + (sortBy === 'stats' ? (sortOrder === 'asc' ? '升序' : '降序') : '排序')"
                >
                    <AppIcon name="sparkles" :size="14" /> 种族值{{ sortBy === 'stats' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
                </button>
            </div>
        </div>


        <div v-if="loading" class="state-container">
            <div class="loading-spinner"></div>
            <p class="state-text">正在加载精灵数据...</p>
        </div>

        <div v-else-if="error" class="state-container state-error">
            <p class="state-text error-text">{{ error }}</p>
            <button class="btn-retry" @click="loadPets">重新加载</button>
        </div>

        <!-- 移动端卡片列表 -->
        <div v-if="isMobile" class="mobile-card-list">
            <div v-if="filteredPets.length === 0" class="mobile-empty">暂无匹配的精灵数据</div>
            <div
                v-for="pet in filteredPets"
                :key="pet.id"
                class="mobile-pet-card"
            >
                <div class="mobile-card-top">
                    <img :src="getFullUrl(pet.image_url)" :alt="pet.name" class="mobile-card-thumb" />
                    <div class="mobile-card-info">
                        <div class="mobile-card-name-row">
                            <span class="mobile-card-name">{{ pet.name }}</span>
                            <span
                                class="group-tag"
                                :style="{ background: getGroupColor(pet.group) }"
                            >{{ pet.group }}</span>
                            <span class="stage-tag">{{ pet.stage || 'I阶段' }}</span>
                        </div>
                        <div class="mobile-card-attrs">
                            <img
                                v-for="attr in pet.attributes"
                                :key="attr"
                                :src="getAttributeIconPath(attr)"
                                :alt="attr"
                                :title="attr + '系'"
                                class="attr-icon-sm"
                            />
                            <span v-if="!pet.attributes || pet.attributes.length === 0" class="no-attr">-</span>
                        </div>
                        <div class="mobile-card-meta">
                            <span class="mobile-card-price">
                                种族值:
                                <span class="stat-total-tag">{{ pet.stats?.total || '—' }}</span>
                            </span>
                            <span class="status-tag" :class="pet.is_active ? 'status-active' : (pet.group === '草稿' && !pet.is_active ? 'status-draft' : 'status-inactive')">
                                {{ pet.is_active ? '已上架' : (pet.group === '草稿' && !pet.is_active ? '草稿' : '已下架') }}
                            </span>
                        </div>
                    </div>
                </div>
                <div class="mobile-card-actions">
                    <button v-if="pet.group === '草稿' && !pet.is_active && !showDraftOnly" class="mobile-btn mobile-btn-complete" @click="openEditModal(pet)">
                        <AppIcon name="pen" :size="14" /> 完善
                    </button>
                    <button v-if="pet.group === '草稿' && !pet.is_active && showDraftOnly" class="mobile-btn mobile-btn-finish" @click="completeDraft(pet)">
                        完成
                    </button>
                    <button v-if="!(pet.group === '草稿' && !pet.is_active)" class="mobile-btn mobile-btn-edit" @click="openEditModal(pet)">
                        编辑
                    </button>
                    <button
                        v-if="!(pet.group === '草稿' && !pet.is_active)"
                        class="mobile-btn"
                        :class="pet.is_active ? 'mobile-btn-offline' : 'mobile-btn-online'"
                        @click="handleToggleActive(pet)"
                    >
                        {{ pet.is_active ? '下架' : '上架' }}
                    </button>
                    <button
                        v-if="!(pet.group === '草稿' && !pet.is_active) && !showDraftOnly"
                        class="mobile-btn mobile-btn-draft"
                        @click="moveToDraft(pet)"
                    >
                        存草稿
                    </button>
                    <button class="mobile-btn mobile-btn-delete" @click="confirmDelete(pet)">
                        删除
                    </button>
                </div>
            </div>
        </div>

        <div v-else class="table-wrapper">
            <table class="pet-table">
                <thead>
                    <tr>
                        <th class="col-drag-handle"></th>
                        <th class="col-row-num">#</th>
                        <th class="col-thumb">缩略图</th>
                        <th class="col-name">名称</th>
                        <th class="col-group">分组</th>
                        <th class="col-attr">属性</th>
                        <th class="col-price">种族值</th>
                        <th class="col-stage">阶段</th>
                        <th class="col-status">状态</th>
                        <th class="col-actions">操作</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-if="filteredPets.length === 0">
                        <td colspan="10" class="empty-row">暂无匹配的精灵数据</td>
                    </tr>
                    <tr
                        v-for="(pet, petIdx) in filteredPets"
                        :key="pet.id"
                        class="pet-row"
                        :data-pet-id="pet.id"
                    >
                        <td class="col-drag-handle">
                            <span class="drag-handle" title="拖拽排序"><AppIcon name="grip" :size="16" /></span>
                        </td>
                        <td class="col-row-num">{{ petIdx + 1 }}</td>
                        <td class="col-thumb">
                            <img :src="getFullUrl(pet.image_url)" :alt="pet.name" class="pet-thumb" />
                        </td>
                        <td class="col-name">
                            <span class="pet-name-text">{{ pet.name }}</span>
                        </td>
                        <td class="col-group">
                            <span
                                class="group-tag"
                                :style="{ background: getGroupColor(pet.group) }"
                            >
                                {{ pet.group }}
                            </span>
                        </td>
                        <td class="col-attr">
                            <div class="attr-icons">
                                <img
                                    v-for="attr in pet.attributes"
                                    :key="attr"
                                    :src="getAttributeIconPath(attr)"
                                    :alt="attr"
                                    :title="attr + '系'"
                                    class="attr-icon-sm"
                                />
                                <span v-if="!pet.attributes || pet.attributes.length === 0" class="no-attr">-</span>
                            </div>
                        </td>
                        <td class="col-price">
                            <span class="stat-total-tag">{{ pet.stats?.total || '—' }}</span>
                        </td>
                        <td class="col-stage">
                            <div class="stage-cell">
                                <span class="stage-tag">{{ pet.stage || 'I阶段' }}</span>
                                <span v-if="pet.season" class="season-tag">{{ pet.season }}</span>
                            </div>
                        </td>
                        <td class="col-status">
                            <span class="status-tag" :class="pet.is_active ? 'status-active' : (pet.group === '草稿' && !pet.is_active ? 'status-draft' : 'status-inactive')">
                                {{ pet.is_active ? '已上架' : (pet.group === '草稿' && !pet.is_active ? '草稿' : '已下架') }}
                            </span>
                        </td>
                        <td class="col-actions">
                            <div class="action-buttons">
                                <button v-if="pet.group === '草稿' && !pet.is_active && !showDraftOnly" class="btn-action btn-complete" title="完善信息后上架" @click="openEditModal(pet)">
                                    <AppIcon name="pen" :size="14" />
                                </button>
                                <button v-if="pet.group === '草稿' && !pet.is_active && showDraftOnly" class="btn-action btn-finish" title="完成精灵编辑" @click="completeDraft(pet)">
                                    补
                                </button>
                                <button v-if="!(pet.group === '草稿' && !pet.is_active)" class="btn-action btn-edit" title="编辑" @click="openEditModal(pet)">
                                    编
                                </button>
                                <button
                                    v-if="!(pet.group === '草稿' && !pet.is_active)"
                                    class="btn-action"
                                    :class="pet.is_active ? 'btn-offline' : 'btn-online'"
                                    :title="pet.is_active ? '下架' : '上架'"
                                    @click="handleToggleActive(pet)"
                                >
                                    {{ pet.is_active ? '下' : '上' }}
                                </button>
                                <button
                                    v-if="!(pet.group === '草稿' && !pet.is_active) && !showDraftOnly"
                                    class="btn-action btn-draft-move"
                                    title="存草稿"
                                    @click="moveToDraft(pet)"
                                >
                                    存
                                </button>
                                <button class="btn-action btn-delete" title="删除" @click="confirmDelete(pet)">
                                    删
                                </button>
                            </div>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>

        <!-- 批量导入弹窗 -->
        <div v-if="showBatchModal" class="modal-overlay">
            <div class="modal-card modal-batch">
                <div class="modal-header">
                    <h3 class="modal-title"><AppIcon name="package" :size="18" /> 批量导入精灵</h3>
                    <button class="modal-close" :disabled="batchSubmitting" @click="closeBatchModal"><AppIcon name="x" :size="18" /></button>
                </div>
                <div class="modal-body batch-body">
                    <!-- 拖放区 -->
                    <div
                        class="batch-dropzone"
                        :class="{ 'drag-over': batchDragOver }"
                        @dragover.prevent.stop="batchDragOver = true"
                        @dragleave.prevent.stop="batchDragOver = false"
                        @drop.prevent.stop="handleBatchDrop"
                    >
                        <div class="batch-drop-icon"><AppIcon name="folder" :size="30" /></div>
                        <div class="batch-drop-text">把图片文件夹或图片直接拖到这里</div>
                        <div class="batch-drop-sub">图片名即精灵名 · 同名精灵会自动带出属性</div>
                        <div class="batch-drop-actions">
                            <label class="upload-btn">
                                <input type="file" multiple accept="image/jpeg,image/png,image/gif,image/webp" @change="handleBatchFileSelect" />
                                <AppIcon name="camera" :size="16" /> 选择图片
                            </label>
                            <label class="upload-btn">
                                <input type="file" multiple webkitdirectory accept="image/*" @change="handleBatchFileSelect" />
                                <AppIcon name="folder-open" :size="16" /> 选择文件夹
                            </label>
                        </div>
                    </div>

                    <template v-if="batchItems.length">
                        <!-- 批量默认值 -->
                        <div class="batch-toolbar">
                            <label class="batch-field">
                                <span>统一分组</span>
                                <input v-model="batchDefaultGroup" list="batch-group-options" class="form-input" placeholder="分组" />
                            </label>
                            <div class="batch-field">
                                <span>统一阶段</span>
                                <AppSelect
                                    size="sm"
                                    :model-value="batchDefaultStage"
                                    :options="stageSelectOptions"
                                    @update:model-value="batchDefaultStage = $event || 'I阶段'"
                                />
                            </div>
                            <div class="batch-toolbar-actions">
                                <button class="batch-tool-btn" @click="applyBatchDefaults">应用到全部</button>
                                <button class="batch-tool-btn" @click="rematchBatchByNames">按名字重新匹配</button>
                            </div>
                            <datalist id="batch-group-options">
                                <option v-for="g in importGroupOptions" :key="g" :value="g"></option>
                            </datalist>
                        </div>

                        <!-- 待导入列表 -->
                        <div class="batch-table">
                            <div class="batch-table-head">
                                <span class="col-thumb">图片</span>
                                <span class="col-name">精灵名称</span>
                                <span class="col-attrs">属性</span>
                                <span class="col-group">分组</span>
                                <span class="col-stage">阶段</span>
                                <span class="col-status">状态</span>
                                <span class="col-op"></span>
                            </div>
                            <div v-for="item in batchItems" :key="item.uid" class="batch-item">
                                <div class="batch-row" :class="'st-' + item.status">
                                    <img :src="item.previewUrl" :alt="item.name" class="batch-thumb" :title="item.file.name" />
                                    <div class="col-name">
                                        <input v-model="item.name" class="form-input batch-name-input" placeholder="精灵名称" :disabled="item.status === 'done'" />
                                        <span v-if="item.matched" class="match-badge">已匹配</span>
                                    </div>
                                    <div class="col-attrs">
                                        <button class="batch-attr-toggle" @click="expandedAttrUid = expandedAttrUid === item.uid ? null : item.uid">
                                            <template v-if="item.attributes.length">
                                                <span v-for="attr in item.attributes" :key="attr" class="attr-tag">{{ attr }}</span>
                                            </template>
                                            <span v-else class="attr-empty">选择属性</span>
                                            <span class="attr-caret"><AppIcon name="chevron-down" :size="12" /></span>
                                        </button>
                                    </div>
                                    <div class="col-group">
                                        <input v-model="item.group" list="batch-group-options" class="form-input batch-mini-input" placeholder="分组" :disabled="item.status === 'done'" />
                                    </div>
                                    <div class="col-stage">
                                        <AppSelect
                                            size="sm"
                                            :model-value="item.stage"
                                            :options="stageSelectOptions"
                                            :disabled="item.status === 'done'"
                                            @update:model-value="item.stage = $event || 'I阶段'"
                                        />
                                    </div>
                                    <div class="col-status">
                                        <span class="batch-status" :class="'st-' + item.status">
                                            <template v-if="item.status === 'pending'">待添加</template>
                                            <template v-else-if="item.status === 'uploading'">上传中…</template>
                                            <template v-else-if="item.status === 'saving'">保存中…</template>
                                            <template v-else-if="item.status === 'done'"><AppIcon name="check" :size="12" /> 已添加</template>
                                            <template v-else><AppIcon name="x" :size="12" /> {{ item.error || '失败' }}</template>
                                        </span>
                                    </div>
                                    <div class="col-op">
                                        <button class="batch-remove" :disabled="batchSubmitting" title="移除" @click="removeBatchItem(item)"><AppIcon name="x" :size="14" /></button>
                                    </div>
                                </div>
                                <div v-if="expandedAttrUid === item.uid" class="batch-attr-panel">
                                    <button
                                        v-for="attr in ATTRIBUTES"
                                        :key="attr"
                                        class="attr-chip"
                                        :class="{ selected: item.attributes.includes(attr) }"
                                        @click="toggleItemAttribute(item, attr)"
                                    >
                                        <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-chip-icon" />
                                        <span>{{ attr }}</span>
                                    </button>
                                </div>
                            </div>
                        </div>
                    </template>
                    <div v-else class="batch-empty">还没有图片，拖入文件夹后这里会按精灵名列出每只需要填写的属性</div>
                </div>
                <div class="modal-footer">
                    <span class="batch-progress" v-if="batchSubmitting">
                        导入中 {{ batchProgress.done }} / {{ batchProgress.total }}
                    </span>
                    <span class="batch-progress" v-else-if="batchItems.length">
                        共 {{ batchItems.length }} 张 · 可添加 {{ batchValidCount }} 只
                    </span>
                    <button class="btn-cancel" :disabled="batchSubmitting || !batchItems.length" @click="clearBatchItems">清空</button>
                    <button class="btn-cancel" :disabled="batchSubmitting" @click="closeBatchModal">取消</button>
                    <button
                        class="btn-save"
                        :disabled="batchSubmitting || !batchValidCount"
                        @click="submitBatchImport"
                    >
                        <span v-if="batchSubmitting" class="btn-spinner"></span>
                        {{ batchSubmitting ? '导入中...' : `一键添加 ${batchValidCount} 只精灵` }}
                    </button>
                </div>
            </div>
        </div>

        <!-- 添加/编辑弹窗 -->
        <div v-if="showFormModal" class="modal-overlay" @click.self="closeFormModal">
            <div class="modal-card form-modal">
                    <header class="drawer-head">
                        <div class="drawer-head-main">
                            <h3 class="drawer-title">{{ formTitle }}</h3>
                            <p class="drawer-sub">{{ categoryMeta.hint }}</p>
                        </div>
                        <button class="drawer-close" @click="closeFormModal"><AppIcon name="x" :size="18" /></button>
                    </header>

                    <div class="drawer-body">
                        <!-- 类型切换：决定下方展示哪些区块 -->
                        <div class="type-picker">
                            <button
                                v-for="c in CATEGORIES"
                                :key="c"
                                type="button"
                                class="type-chip"
                                :class="{ active: formData.category === c }"
                                @click="formData.category = c"
                            >{{ c }}</button>
                        </div>

                        <!-- 01 基础信息 -->
                        <section class="form-block">
                            <div class="block-head"><span class="block-index">01</span>基础信息</div>
                            <div class="block-body">
                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">精灵名称 <i>*</i></label>
                                        <input v-model="formData.name" type="text" placeholder="请输入精灵名称" class="field-input" />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">阶段</label>
                                        <AppSelect
                                            :model-value="formData.stage"
                                            :options="stageSelectOptions"
                                            @update:model-value="formData.stage = $event || 'I阶段'"
                                        />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">图鉴编号</label>
                                        <input v-model="formData.dex_number" type="text" placeholder="如 021" class="field-input" />
                                    </div>
                                </div>

                                <div class="field">
                                    <label class="field-label">精灵图片 <i>*</i></label>
                                    <div class="image-input-row">
                                        <input v-model="formData.image_url" type="text" placeholder="图片地址，或从本地选择" class="field-input" />
                                        <label class="mini-upload" :class="{ uploading, 'drag-over': isDragOver }" @dragover="handleDragOver" @dragleave="handleDragLeave" @drop="handleDrop">
                                            <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" @change="handleFileSelect" />
                                            <AppIcon name="upload" :size="14" />
                                            <span>{{ uploadProgress || '上传' }}</span>
                                        </label>
                                    </div>
                                    <div v-if="formData.image_url" class="image-preview">
                                        <img :src="getFullUrl(formData.image_url)" alt="预览" class="preview-img" />
                                    </div>
                                </div>

                                <div class="field">
                                    <label class="field-label">精灵属性 <i>*</i></label>
                                    <div class="attr-select-grid">
                                        <button
                                            v-for="attr in ATTRIBUTES"
                                            :key="attr"
                                            type="button"
                                            class="attr-select-btn"
                                            :class="{ selected: formData.attributes.includes(attr) }"
                                            @click="toggleAttribute(attr)"
                                        >
                                            <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-select-icon" />
                                            <span>{{ attr }}</span>
                                        </button>
                                    </div>
                                </div>

                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">分组 <i>*</i></label>
                                        <AppSelect
                                            :model-value="formData.is_custom_group ? '__custom__' : formData.group"
                                            :options="formGroupOptions"
                                            placeholder="请选择分组"
                                            @update:model-value="setFormGroup"
                                        />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">
                                            登场赛季
                                            <span v-if="categoryMeta.extra === 'season'" class="field-tip">建议填写</span>
                                        </label>
                                        <input v-model="formData.season" type="text" placeholder="如 S2" class="field-input" />
                                    </div>
                                </div>

                                <div v-if="formData.is_custom_group" class="custom-group-panel">
                                    <input v-model="formData.custom_group" type="text" placeholder="输入自定义分组名称" class="field-input" />
                                    <div class="color-picker-row">
                                        <input type="color" v-model="formData.custom_group_color" class="color-input-native" />
                                        <span class="color-preview-dot" :style="{ background: formData.custom_group_color }"></span>
                                        <span class="color-hex-text">{{ formData.custom_group_color }}</span>
                                    </div>
                                    <div class="preset-colors">
                                        <button
                                            v-for="c in PRESET_COLORS"
                                            :key="c"
                                            type="button"
                                            class="preset-color-btn"
                                            :class="{ selected: formData.custom_group_color === c }"
                                            :style="{ background: c }"
                                            @click="formData.custom_group_color = c"
                                            :title="c"
                                        ></button>
                                    </div>
                                </div>
                            </div>
                        </section>

                        <!-- 02 外观 -->
                        <section v-if="categoryMeta.appearance" class="form-block">
                            <div class="block-head"><span class="block-index">02</span>外观素材<span class="block-optional">选填</span></div>
                            <div class="block-body">
                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">详情立绘地址</label>
                                        <input v-model="formData.portrait_url" type="text" placeholder="留空则使用精灵图片" class="field-input" />
                                        <div v-if="formData.portrait_url" class="image-preview small">
                                            <img :src="getFullUrl(formData.portrait_url)" alt="立绘预览" class="preview-img" />
                                        </div>
                                    </div>
                                    <div class="field">
                                        <label class="field-label">异色蛋图片</label>
                                        <input v-model="formData.egg_image" type="text" placeholder="异色蛋图片地址" class="field-input" />
                                        <div v-if="formData.egg_image" class="image-preview small">
                                            <img :src="getFullUrl(formData.egg_image)" alt="异色蛋预览" class="preview-img" />
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </section>

                        <!-- 03 战斗数据 -->
                        <section v-if="categoryMeta.combat" class="form-block">
                            <div class="block-head"><span class="block-index">03</span>战斗数据<span class="block-optional">选填</span></div>
                            <div class="block-body">
                                <div class="field">
                                    <label class="field-label">各项种族值<span class="stat-total-inline">总和 {{ statTotal }}</span></label>
                                    <div class="stats-grid">
                                        <div v-for="s in [
                                            { key: 'hp', label: '生命' },
                                            { key: 'atk', label: '物攻' },
                                            { key: 'matk', label: '魔攻' },
                                            { key: 'def', label: '物防' },
                                            { key: 'mdef', label: '魔防' },
                                            { key: 'spd', label: '速度' }
                                        ]" :key="s.key" class="stat-field">
                                            <span class="stat-name">{{ s.label }}</span>
                                            <input v-model.number="formData.stats[s.key]" type="number" min="0" class="field-input stat-input" />
                                        </div>
                                    </div>
                                </div>

                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">特性名称</label>
                                        <input v-model="formData.trait_name" type="text" placeholder="如 火焰之躯" class="field-input" />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">特性图标地址</label>
                                        <input v-model="formData.trait_icon" type="text" placeholder="特性图标 URL（选填）" class="field-input" />
                                    </div>
                                </div>

                                <div class="field">
                                    <label class="field-label">特性说明</label>
                                    <textarea v-model="formData.trait_desc" rows="2" placeholder="描述特性效果" class="field-textarea"></textarea>
                                </div>

                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">身高/体重</label>
                                        <input v-model="formData.height_weight" type="text" placeholder="如 0.8m / 12kg" class="field-input" />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">蛋组</label>
                                        <input v-model="formData.egg_group" type="text" placeholder="如 龙组 / 飞行组" class="field-input" />
                                    </div>
                                </div>
                            </div>
                        </section>

                        <!-- 04 获取与展示 -->
                        <section class="form-block">
                            <div class="block-head"><span class="block-index">04</span>获取与展示</div>
                            <div class="block-body">
                                <div class="field-grid">
                                    <div class="field">
                                        <label class="field-label">
                                            星光值
                                            <span v-if="categoryMeta.extra === 'star'" class="field-tip">建议填写</span>
                                        </label>
                                        <input v-model.number="formData.star_value" type="number" min="0" class="field-input" />
                                    </div>
                                    <div class="field">
                                        <label class="field-label">洛克贝</label>
                                        <input v-model.number="formData.review_price" type="number" min="0" class="field-input" />
                                    </div>
                                </div>

                                <div class="field">
                                    <label class="field-label">
                                        获取来源链接
                                        <span v-if="categoryMeta.extra === 'source'" class="field-tip">建议填写</span>
                                    </label>
                                    <input v-model="formData.source_url" type="text" placeholder="https://..." class="field-input" />
                                </div>

                                <div class="field">
                                    <label class="field-label">精灵描述</label>
                                    <textarea v-model="formData.description" rows="3" placeholder="请输入精灵描述" class="field-textarea"></textarea>
                                </div>
                            </div>
                        </section>
                    </div>

                    <footer class="drawer-foot">
                        <button class="btn-cancel" @click="closeFormModal">取消</button>
                        <button class="btn-draft" :disabled="formSubmitting || !formData.name.trim()" @click="handleSaveDraft">
                            <span v-if="formSubmitting" class="btn-spinner"></span>
                            {{ formSubmitting ? '保存中...' : '存草稿' }}
                        </button>
                        <button
                            class="btn-save"
                            :disabled="formSubmitting || !formData.name.trim() || !formData.image_url.trim() || !effectiveGroup"
                            @click="handleFormSubmit"
                        >
                            <span v-if="formSubmitting" class="btn-spinner"></span>
                            {{ formSubmitting ? '保存中...' : '保存' }}
                        </button>
                    </footer>
            </div>
        </div>

        <!-- 删除确认弹窗 -->
        <div v-if="showDeleteConfirm" class="modal-overlay">
            <div class="modal-card modal-confirm">
                <div class="modal-header modal-header-danger">
                    <h3 class="modal-title">确认删除</h3>
                    <button class="modal-close" @click="closeDeleteConfirm"><AppIcon name="x" :size="18" /></button>
                </div>
                <div class="modal-body confirm-body">
                    <div class="confirm-icon"><AppIcon name="alert" :size="44" /></div>
                    <p class="confirm-text">
                        确定要删除精灵 <strong>"{{ deletingPet?.name }}"</strong> 吗？
                    </p>
                    <p class="confirm-hint">此操作不可撤销</p>
                </div>
                <div class="modal-footer">
                    <button class="btn-cancel" @click="closeDeleteConfirm">取消</button>
                    <button
                        class="btn-save btn-danger"
                        :disabled="deleteSubmitting"
                        @click="handleDelete"
                    >
                        <span v-if="deleteSubmitting" class="btn-spinner"></span>
                        {{ deleteSubmitting ? '删除中...' : '确认删除' }}
                    </button>
                </div>
            </div>
        </div>
    </div>
</template>

<style scoped>
.pet-manage-page {
    position: relative;
    z-index: 1;
    min-height: 100%;
}

.pet-manage-page::before {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: url('/images/bg/阿布星星蓝色.png') center center / cover no-repeat;
    z-index: -2;
}

.pet-manage-page::after {
    content: '';
    position: fixed;
    top: 0;
    left: var(--sidebar-width, 220px);
    right: 0;
    bottom: 0;
    background: rgba(241, 245, 249, 0.5);
    z-index: -1;
}

.pet-manage-page.draft-mode::before {
    background: url('/images/bg/菊花梨五角星黄色.png') center center / cover no-repeat;
}

.pet-manage-page.draft-mode::after {
    background: rgba(241, 245, 249, 0.5);
}

/* ======== 页面头部 ======== */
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

.btn-add {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 38px;
    padding: 0 16px;
    border: 1px solid #2563eb;
    border-radius: 10px;
    font-size: 13.5px;
    font-weight: 600;
    letter-spacing: 0.2px;
    color: #fff;
    background: #2563eb;
    cursor: pointer;
    transition: background 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    position: relative;
    white-space: nowrap;
}

.btn-add::before {
    display: none;
}

.btn-add:hover {
    background: #1d4ed8;
    border-color: #1d4ed8;
    transform: none;
    box-shadow: 0 2px 8px -2px rgba(37, 99, 235, 0.45);
}

.btn-add:active {
    transform: none;
    background: #1e40af;
    box-shadow: none;
}

.btn-add-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 16px;
    font-weight: 400;
    line-height: 1;
}

/* ======== 批量操作按钮 ======== */
.header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.btn-batch {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 38px;
    padding: 0 15px;
    border: 1px solid rgba(148, 163, 184, 0.35);
    border-radius: 10px;
    font-size: 13.5px;
    font-weight: 600;
    color: #475569;
    background: #ffffff;
    cursor: pointer;
    transition: background 0.16s ease, border-color 0.16s ease, color 0.16s ease;
    white-space: nowrap;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
}

.btn-batch:disabled {
    opacity: 0.55;
    cursor: not-allowed;
    transform: none !important;
}

.btn-batch-on {
    color: #0f766e;
    border-color: rgba(13, 148, 136, 0.4);
    background: rgba(13, 148, 136, 0.07);
}

.btn-batch-on:hover:not(:disabled) {
    transform: none;
    background: rgba(13, 148, 136, 0.13);
    border-color: rgba(13, 148, 136, 0.55);
    box-shadow: none;
}

.btn-batch-off {
    color: #b91c1c;
    border-color: rgba(239, 68, 68, 0.35);
    background: rgba(239, 68, 68, 0.06);
}

.btn-batch-off:hover:not(:disabled) {
    transform: none;
    background: rgba(239, 68, 68, 0.12);
    border-color: rgba(239, 68, 68, 0.5);
    box-shadow: none;
}

/* ======== 筛选栏 ======== */
.filter-bar {
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
    background: rgba(255, 255, 255, 0.76);
    border-radius: 16px;
    padding: 12px 16px;
    margin-bottom: 16px;
    box-shadow: 0 12px 28px -20px rgba(15, 23, 42, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    border: 1px solid rgba(148, 163, 184, 0.2);
    backdrop-filter: blur(10px);
}

.filter-label {
    font-size: 13px;
    font-weight: 700;
    color: #475569;
    white-space: nowrap;
    margin-right: 4px;
}

.search-box {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 1;
    min-width: 200px;
}

.search-icon {
    font-size: 16px;
    flex-shrink: 0;
}

.search-input {
    flex: 1;
    padding: 10px 16px;
    border-radius: 10px;
    border: 2px solid #e2e8f0;
    font-size: 14px;
    font-weight: 500;
    outline: none;
    transition: all 0.25s ease;
    background: #f8fafc;
    color: #1e293b;
}

.search-input:focus {
    border-color: #2563eb;
    box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
    background: #fff;
}

.filter-group {
    display: flex;
    align-items: center;
    gap: 8px;
}

.filter-attributes {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.attribute-buttons {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    align-items: center;
}

.attr-btn {
    padding: 6px 14px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 700;
    border: 2px solid #e2e8f0;
    background: #fff;
    color: #475569;
    cursor: pointer;
    transition: all 0.2s ease;
}

.attr-btn:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

.attr-btn.active {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: #fff;
    border-color: transparent;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
}

.attr-icon-btn {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    padding: 4px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.attr-icon-img {
    width: 24px;
    height: 24px;
    object-fit: contain;
}

.btn-refresh {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 10px 20px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 700;
    border: 2px solid #e2e8f0;
    background: #fff;
    color: #475569;
    cursor: pointer;
    transition: all 0.2s ease;
    white-space: nowrap;
}

.btn-refresh:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

.btn-refresh:active {
    transform: translateY(-2px) scale(0.97);
}

/* ======== 排序按钮 ======== */
.btn-sort {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 10px 20px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 700;
    border: 2px solid #e2e8f0;
    background: #fff;
    color: #475569;
    cursor: pointer;
    transition: all 0.2s ease;
    white-space: nowrap;
}

.btn-sort:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

.btn-sort:active {
    transform: translateY(-2px) scale(0.97);
}

.btn-sort.active {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: #fff;
    border-color: transparent;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
}

.sort-buttons {
    display: flex;
    align-items: center;
    gap: 8px;
}

.refresh-icon {
    font-size: 14px;
}

/* ======== 状态容器 ======== */
.state-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 80px 20px;
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.55) 0%, rgba(248, 250, 252, 0.5) 100%);
    border-radius: 20px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.5);
    border: 2px solid rgba(37, 99, 235, 0.12);
    backdrop-filter: blur(6px);
}

.state-error {
    border-color: rgba(239, 68, 68, 0.25);
}

.loading-spinner {
    width: 48px;
    height: 48px;
    border: 4px solid rgba(37, 99, 235, 0.15);
    border-top-color: #2563eb;
    border-right-color: #3b82f6;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
    margin-bottom: 20px;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

.state-text {
    font-size: 15px;
    color: #475569;
    font-weight: 600;
}

.error-text {
    color: #ef4444;
    margin-bottom: 20px;
}

.btn-retry {
    padding: 10px 28px;
    border: none;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
    cursor: pointer;
    transition: all 0.25s ease;
    box-shadow: 0 4px 14px rgba(59, 130, 246, 0.35);
}

.btn-retry:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(59, 130, 246, 0.5);
}

/* ======== 表格 ======== */
.table-wrapper {
    background: rgba(255, 255, 255, 0.76);
    border-radius: 16px;
    box-shadow: 0 12px 28px -20px rgba(15, 23, 42, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    border: 1px solid rgba(148, 163, 184, 0.2);
    overflow: hidden;
    backdrop-filter: blur(10px);
}

.pet-table {
    width: 100%;
    border-collapse: collapse;
    table-layout: auto;
}

.pet-table thead {
    background: linear-gradient(180deg, rgba(241, 245, 249, 0.95), rgba(233, 240, 249, 0.9));
}

.pet-table th {
    padding: 12px 16px;
    font-size: 12.5px;
    font-weight: 700;
    color: #64748b;
    text-align: left;
    letter-spacing: 0.5px;
    white-space: nowrap;
    border-bottom: 1px solid rgba(148, 163, 184, 0.24);
}

.col-drag-handle { width: 36px; }
.col-row-num { width: 40px; text-align: center; font-weight: 700; color: #94a3b8; font-size: 13px; }
.col-thumb { width: 72px; }
.col-name { min-width: 120px; }
.col-group { min-width: 100px; }
.col-attr { min-width: 140px; }
.col-price { width: 90px; }
.col-stage { width: 86px; }
.col-status { width: 96px; }
.col-actions { width: 140px; }

.pet-table tbody tr {
    transition: background 0.2s ease, transform 0.2s cubic-bezier(0.2,0,0,1), opacity 0.2s;
    border-bottom: 1px solid rgba(226, 232, 240, 0.6);
    will-change: transform;
}

.pet-table tbody tr:last-child {
    border-bottom: none;
}

.pet-table tbody tr:hover {
    background: rgba(37, 99, 235, 0.04);
}

.pet-table td {
    padding: 12px 16px;
    vertical-align: middle;
}

.pet-row {
    transition: all 0.2s ease;
    cursor: default;
}

.drag-handle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: grab;
    font-size: 18px;
    color: #94a3b8;
    padding: 4px;
    transition: color 0.2s, background 0.2s;
    user-select: none;
    line-height: 1;
    touch-action: none;
    border-radius: 6px;
}

/* SortableJS 拖拽状态 */
.drag-ghost {
    opacity: 0.35;
    background: rgba(37, 99, 235, 0.06) !important;
}

.drag-chosen {
    background: rgba(37, 99, 235, 0.08) !important;
}

.drag-dragging {
    opacity: 0.45;
}

.drag-handle:active {
    cursor: grabbing;
}

.pet-row:hover .drag-handle {
    color: #2563eb;
}

.empty-row {
    text-align: center !important;
    padding: 48px 16px !important;
    color: #94a3b8;
    font-size: 15px;
    font-weight: 600;
}

.pet-thumb {
    width: 40px;
    height: 40px;
    border-radius: 8px;
    object-fit: cover;
    border: 2px solid rgba(37, 99, 235, 0.15);
    transition: all 0.2s ease;
    background: #f1f5f9;
}

.pet-row:hover .pet-thumb {
    transform: scale(1.08);
    border-color: rgba(37, 99, 235, 0.4);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
}

.pet-name-text {
    font-size: 15px;
    font-weight: 700;
    color: #1e293b;
}

.group-tag {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
    color: #fff;
    letter-spacing: 0.3px;
    white-space: nowrap;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.15);
}

.attr-icons {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    align-items: center;
}

.attr-icon-sm {
    width: 26px;
    height: 26px;
    border-radius: 5px;
    object-fit: contain;
    background: #f8fafc;
    border: 1px solid rgba(0, 0, 0, 0.06);
    transition: all 0.2s ease;
}

.attr-icons {
    display: flex;
    align-items: center;
    gap: 6px;
}

.pet-row:hover .attr-icon-sm {
    transform: scale(1.1);
}

.no-attr {
    font-size: 13px;
    color: #94a3b8;
}

.stage-tag {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.3px;
    white-space: nowrap;
    background: rgba(59, 130, 246, 0.1);
    color: #2563eb;
    border: 1px solid rgba(59, 130, 246, 0.25);
}

.stage-cell {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}

.season-tag {
    display: inline-block;
    padding: 4px 9px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
    background: rgba(16, 185, 129, 0.12);
    color: #047857;
    border: 1px solid rgba(16, 185, 129, 0.28);
}

.status-tag {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.3px;
    white-space: nowrap;
}

.status-active {
    background: rgba(16, 185, 129, 0.12);
    color: #059669;
    border: 1px solid rgba(16, 185, 129, 0.3);
}

.status-inactive {
    background: rgba(148, 163, 184, 0.12);
    color: #64748b;
    border: 1px solid rgba(148, 163, 184, 0.3);
}

.status-draft {
    background: rgba(37, 99, 235, 0.1);
    color: #2563eb;
    border: 1px solid rgba(37, 99, 235, 0.25);
}

.action-buttons {
    display: flex;
    gap: 6px;
}

.btn-action {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: none;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    white-space: nowrap;
    position: relative;
    overflow: hidden;
    gap: 4px;
    padding: 6px 12px;
    min-width: 32px;
}

.btn-action::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
    transition: left 0.5s;
}

.btn-action:hover::before {
    left: 100%;
}

.btn-action:hover {
    transform: translateY(-2px);
}

.btn-action:active {
    transform: translateY(-1px) scale(0.97);
}

.btn-edit {
    color: #fff;
    background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
    box-shadow: 0 2px 8px rgba(6, 182, 212, 0.3);
}

.btn-edit:hover {
    box-shadow: 0 6px 18px rgba(6, 182, 212, 0.45);
}

.btn-online {
    color: #fff;
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3);
}

.btn-online:hover {
    box-shadow: 0 6px 18px rgba(16, 185, 129, 0.45);
}

.btn-offline {
    color: #fff;
    background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
    box-shadow: 0 2px 8px rgba(6, 182, 212, 0.3);
}

.btn-offline:hover {
    box-shadow: 0 6px 18px rgba(6, 182, 212, 0.45);
}

.total-count-badge {
    display: inline-flex;
    align-items: center;
    font-size: 13px;
    font-weight: 600;
    color: #475569;
    background: rgba(255, 255, 255, 0.65);
    padding: 6px 16px;
    border-radius: 20px;
    border: 1px solid rgba(226, 232, 240, 0.5);
    backdrop-filter: blur(4px);
    white-space: nowrap;
}

.btn-draft-move {
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.btn-draft-move:hover {
    box-shadow: 0 6px 18px rgba(245, 158, 11, 0.45);
}

.btn-delete {
    color: #fff;
    background: linear-gradient(135deg, #f87171 0%, #ef4444 100%);
    box-shadow: 0 2px 8px rgba(248, 113, 113, 0.3);
}

.btn-delete:hover {
    box-shadow: 0 6px 18px rgba(248, 113, 113, 0.45);
}

.btn-complete {
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.btn-complete:hover {
    box-shadow: 0 6px 18px rgba(245, 158, 11, 0.45);
}

.btn-complete:hover .btn-action,
.btn-draft-move:hover .btn-action,
.btn-delete:hover .btn-action,
.btn-edit:hover .btn-action {
    transform: none;
}

.action-buttons {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}

.btn-finish {
    width: auto !important;
    padding: 4px 16px !important;
    font-size: 14px;
    font-weight: 800;
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    border-radius: 8px;
    white-space: nowrap;
    gap: 4px;
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.btn-finish:hover {
    background: linear-gradient(135deg, #d97706 0%, #b45309 100%) !important;
    box-shadow: 0 6px 18px rgba(245, 158, 11, 0.45) !important;
    transform: translateY(-2px) scale(1.05) !important;
}

/* ======== 整页拖入 & 批量导入 ======== */
.page-drop-mask {
    position: fixed;
    inset: 0;
    z-index: 2000;
    background: rgba(15, 23, 42, 0.55);
    backdrop-filter: blur(4px);
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: none;
}

.page-drop-card {
    padding: 36px 56px;
    border-radius: 22px;
    border: 3px dashed rgba(255, 255, 255, 0.7);
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.92) 0%, rgba(29, 78, 216, 0.92) 100%);
    color: #fff;
    text-align: center;
    box-shadow: 0 24px 70px rgba(15, 23, 42, 0.45);
    animation: modalIn 0.25s ease;
}

.page-drop-icon {
    font-size: 46px;
    margin-bottom: 10px;
}

.page-drop-title {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 1px;
}

.page-drop-hint {
    margin-top: 8px;
    font-size: 13px;
    color: rgba(255, 255, 255, 0.8);
}

.modal-batch {
    max-width: 1080px;
}

.batch-body {
    max-height: 62vh;
}

.batch-dropzone {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    padding: 22px 16px;
    border-radius: 14px;
    border: 2px dashed #cbd5e1;
    background: #f8fafc;
    text-align: center;
    transition: all 0.2s ease;
}

.batch-dropzone.drag-over {
    border-color: #2563eb;
    border-style: solid;
    background: rgba(37, 99, 235, 0.06);
    transform: scale(1.01);
}

.batch-drop-icon {
    font-size: 30px;
}

.batch-drop-text {
    font-size: 15px;
    font-weight: 700;
    color: #334155;
}

.batch-drop-sub {
    font-size: 12px;
    color: #94a3b8;
}

.batch-drop-actions {
    display: flex;
    gap: 10px;
    margin-top: 8px;
    flex-wrap: wrap;
    justify-content: center;
}

.batch-toolbar {
    display: flex;
    align-items: flex-end;
    gap: 12px;
    flex-wrap: wrap;
    margin: 16px 0 12px;
    padding: 12px 14px;
    border-radius: 12px;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
}

.batch-field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 12px;
    font-weight: 700;
    color: #64748b;
}

.batch-field .form-input {
    width: 130px;
    padding: 6px 10px;
    font-size: 13px;
}

.batch-field input[type="number"] {
    width: 90px;
}

.batch-toolbar-actions {
    display: flex;
    gap: 8px;
    margin-left: auto;
}

.batch-tool-btn {
    padding: 8px 14px;
    border-radius: 9px;
    border: 1px solid #cbd5e1;
    background: #fff;
    color: #334155;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s ease;
}

.batch-tool-btn:hover {
    border-color: #2563eb;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.05);
}

.batch-table {
    display: flex;
    flex-direction: column;
    gap: 6px;
}

.batch-table-head,
.batch-row {
    display: grid;
    grid-template-columns: 56px minmax(140px, 1.4fr) minmax(160px, 1.6fr) minmax(110px, 1fr) 76px 104px 84px 32px;
    gap: 8px;
    align-items: center;
}

.batch-table-head {
    padding: 0 8px 4px;
    font-size: 12px;
    font-weight: 700;
    color: #94a3b8;
}

.batch-item {
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    background: #fff;
    overflow: hidden;
}

.batch-row {
    padding: 8px;
    transition: background 0.2s ease;
}

.batch-row:hover {
    background: #f8fafc;
}

.batch-row.st-done {
    background: rgba(34, 197, 94, 0.06);
}

.batch-row.st-error {
    background: rgba(239, 68, 68, 0.06);
}

.batch-thumb {
    width: 44px;
    height: 44px;
    border-radius: 10px;
    object-fit: cover;
    background: #f1f5f9;
    border: 1px solid rgba(37, 99, 235, 0.15);
}

.batch-name-input,
.batch-mini-input {
    width: 100%;
    padding: 7px 10px;
    font-size: 13px;
}

.col-name {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
}

.match-badge {
    flex-shrink: 0;
    padding: 2px 6px;
    border-radius: 6px;
    font-size: 10px;
    font-weight: 800;
    color: #0369a1;
    background: rgba(14, 165, 233, 0.12);
    border: 1px solid rgba(14, 165, 233, 0.3);
}

.batch-attr-toggle {
    display: flex;
    align-items: center;
    gap: 4px;
    width: 100%;
    padding: 6px 8px;
    border-radius: 9px;
    border: 1px solid #e2e8f0;
    background: #f8fafc;
    cursor: pointer;
    transition: all 0.2s ease;
    flex-wrap: wrap;
}

.batch-attr-toggle:hover {
    border-color: #2563eb;
}

.attr-tag {
    padding: 1px 6px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 700;
    color: #1d4ed8;
    background: rgba(37, 99, 235, 0.1);
}

.attr-empty {
    font-size: 12px;
    color: #94a3b8;
}

.attr-caret {
    margin-left: auto;
    font-size: 10px;
    color: #94a3b8;
}

.batch-attr-panel {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 10px 12px 12px;
    border-top: 1px dashed #e2e8f0;
    background: #f8fafc;
}

.attr-chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 5px 10px;
    border-radius: 8px;
    border: 1px solid #e2e8f0;
    background: #fff;
    color: #64748b;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s ease;
}

.attr-chip:hover {
    border-color: #2563eb;
    color: #2563eb;
}

.attr-chip.selected {
    background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
    border-color: transparent;
    color: #fff;
    box-shadow: 0 3px 10px rgba(37, 99, 235, 0.3);
}

.attr-chip-icon {
    width: 16px;
    height: 16px;
    object-fit: contain;
}

.batch-status {
    font-size: 12px;
    font-weight: 700;
    color: #94a3b8;
}

.batch-status.st-uploading,
.batch-status.st-saving {
    color: #2563eb;
}

.batch-status.st-done {
    color: #16a34a;
}

.batch-status.st-error {
    color: #dc2626;
}

.batch-remove {
    width: 26px;
    height: 26px;
    border-radius: 8px;
    border: 1px solid #e2e8f0;
    background: #fff;
    color: #94a3b8;
    font-size: 16px;
    line-height: 1;
    cursor: pointer;
    transition: all 0.2s ease;
}

.batch-remove:hover:not(:disabled) {
    border-color: #ef4444;
    color: #ef4444;
    background: rgba(239, 68, 68, 0.06);
}

.batch-remove:disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

.batch-empty {
    padding: 26px 12px;
    text-align: center;
    font-size: 13px;
    color: #94a3b8;
}

.batch-progress {
    margin-right: auto;
    font-size: 13px;
    font-weight: 700;
    color: #2563eb;
}

@media (max-width: 900px) {
    .batch-table-head {
        display: none;
    }

    .batch-row {
        grid-template-columns: 48px 1fr 32px;
        grid-template-areas:
            'thumb name op'
            'thumb attrs op'
            'group group stage'
            'price price status';
        row-gap: 6px;
    }

    .batch-thumb { grid-area: thumb; }
    .col-name { grid-area: name; }
    .col-attrs { grid-area: attrs; }
    .col-group { grid-area: group; }
    .col-price { grid-area: price; }
    .col-stage { grid-area: stage; }
    .col-status { grid-area: status; }
    .col-op { grid-area: op; }
}

/* ======== 弹窗 ======== */
.modal-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(15, 23, 42, 0.6);
    backdrop-filter: blur(6px);
    display: flex;
    justify-content: center;
    align-items: flex-start;
    z-index: 1000;
    padding: 48px 20px;
    overflow-y: auto;
    animation: overlayIn 0.25s ease;
}

@keyframes overlayIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.modal-card {
    background: #fff;
    border-radius: 20px;
    width: 100%;
    max-width: 620px;
    box-shadow: 0 24px 80px rgba(15, 23, 42, 0.35), 0 0 0 1px rgba(59, 130, 246, 0.1) inset;
    animation: modalIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
    position: relative;
    border: 2px solid rgba(59, 130, 246, 0.15);
}

@keyframes modalIn {
    from {
        opacity: 0;
        transform: translateY(40px) scale(0.95);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

.modal-confirm {
    max-width: 440px;
}

.modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 28px;
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 50%, #1e40af 100%);
    border-radius: 20px 20px 0 0;
    border-bottom: 2px solid rgba(59, 130, 246, 0.3);
}

.modal-header-danger {
    background: linear-gradient(135deg, #7f1d1d 0%, #991b1b 50%, #7f1d1d 100%);
    border-bottom-color: rgba(239, 68, 68, 0.3);
}

.modal-title {
    font-size: 18px;
    font-weight: 800;
    color: #fff;
    letter-spacing: 1px;
    margin: 0;
}

.modal-close {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: 2px solid rgba(255, 255, 255, 0.25);
    background: rgba(255, 255, 255, 0.1);
    color: #fff;
    font-size: 22px;
    cursor: pointer;
    transition: all 0.25s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    line-height: 1;
}

.modal-close:hover {
    background: rgba(239, 68, 68, 0.85);
    border-color: rgba(239, 68, 68, 0.85);
    transform: rotate(90deg) scale(1.1);
    box-shadow: 0 6px 20px rgba(239, 68, 68, 0.4);
}

.modal-body {
    padding: 24px 28px;
    max-height: 60vh;
    overflow-y: auto;
}

.confirm-body {
    text-align: center;
    padding: 36px 28px;
}

.confirm-icon {
    font-size: 48px;
    margin-bottom: 16px;
}

.confirm-text {
    font-size: 16px;
    color: #334155;
    font-weight: 500;
    line-height: 1.6;
    margin: 0;
}

.confirm-hint {
    font-size: 13px;
    color: #94a3b8;
    margin: 8px 0 0;
}

/* ======== 表单 ======== */
.form-input {
    padding: 10px 14px;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
    background: #f8fafc;
    outline: none;
    transition: all 0.2s ease;
}

.form-input:focus {
    border-color: #2563eb;
    box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.1);
    background: #fff;
}

.form-input::placeholder {
    color: #cbd5e1;
}

/* 颜色选择器 */
.color-picker-row {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-top: 8px;
}

.color-input-native {
    width: 40px;
    height: 36px;
    border: 2px solid #e2e8f0;
    border-radius: 8px;
    cursor: pointer;
    padding: 2px;
    background: #fff;
    transition: border-color 0.2s ease;
}

.color-input-native:hover {
    border-color: #2563eb;
}

.color-preview-dot {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 2px solid rgba(15, 23, 42, 0.12);
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.12);
}

.color-hex-text {
    font-size: 13px;
    font-weight: 600;
    color: #475569;
    font-family: monospace;
}

.preset-colors {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
}

.preset-color-btn {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    border: 3px solid transparent;
    cursor: pointer;
    transition: all 0.2s ease;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.1);
}

.preset-color-btn:hover {
    transform: scale(1.2);
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.2);
}

.preset-color-btn.selected {
    border-color: #1e293b;
    transform: scale(1.2);
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.3);
}

.image-preview {
    margin-top: 8px;
    display: flex;
    justify-content: center;
    background: #f8fafc;
    border-radius: 12px;
    padding: 12px;
    border: 2px dashed #e2e8f0;
}

.preview-img {
    width: 80px;
    height: 80px;
    border-radius: 10px;
    object-fit: cover;
    border: 2px solid rgba(37, 99, 235, 0.15);
    background: #f1f5f9;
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
    border-color: #2563eb;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.04);
}

.upload-btn.drag-over {
    border-color: #2563eb;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.08);
    border-style: solid;
    transform: scale(1.02);
}

.upload-btn.uploading {
    opacity: 0.6;
    cursor: not-allowed;
    pointer-events: none;
}

.upload-btn input[type="file"] {
    display: none;
}

.attr-select-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
}

.attr-select-btn {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    padding: 8px 4px;
    border-radius: 10px;
    font-size: 12px;
    font-weight: 700;
    border: 2px solid #e2e8f0;
    background: #fff;
    color: #64748b;
    cursor: pointer;
    transition: all 0.2s ease;
}

.attr-select-btn:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.12);
}

.attr-select-btn.selected {
    background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
    color: #fff;
    border-color: transparent;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
}

.attr-select-icon {
    width: 24px;
    height: 24px;
    object-fit: contain;
}

/* ======== 弹窗底部 ======== */
.modal-footer {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    padding: 16px 28px 20px;
    border-top: 1px solid #e2e8f0;
}

.btn-cancel {
    padding: 10px 24px;
    border: 2px solid #e2e8f0;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 700;
    color: #475569;
    background: #fff;
    cursor: pointer;
    transition: all 0.2s ease;
}

.btn-cancel:hover {
    border-color: #94a3b8;
    background: #f1f5f9;
    transform: translateY(-1px);
}

.btn-save {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 28px;
    border: none;
    border-radius: 12px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.3);
}

.btn-save:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(37, 99, 235, 0.45);
}

.btn-save:active:not(:disabled) {
    transform: translateY(0) scale(0.98);
}

.btn-save:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

.btn-draft {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 36px;
    padding: 0 16px;
    border: 1px solid rgba(37, 99, 235, 0.35);
    border-radius: 10px;
    font-size: 13.5px;
    font-weight: 600;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.06);
    cursor: pointer;
    transition: background 0.16s ease, border-color 0.16s ease;
}

.btn-draft:hover:not(:disabled) {
    background: rgba(37, 99, 235, 0.12);
    border-color: rgba(37, 99, 235, 0.55);
    transform: none;
    box-shadow: none;
}

.btn-draft:active:not(:disabled) {
    transform: none;
}

.btn-draft:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.btn-danger {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
    box-shadow: 0 4px 14px rgba(239, 68, 68, 0.3);
}

.btn-danger:hover:not(:disabled) {
    box-shadow: 0 8px 22px rgba(239, 68, 68, 0.45);
}

.btn-spinner {
    width: 18px;
    height: 18px;
    border: 2px solid rgba(255, 255, 255, 0.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
}

@media (max-width: 768px) {
    .page-header {
        flex-direction: column;
        align-items: stretch;
        gap: 12px;
    }

    .filter-bar {
        flex-direction: column;
        align-items: stretch;
    }

    .filter-attributes {
        flex-direction: column;
        align-items: flex-start;
    }

    .attr-select-grid {
        grid-template-columns: repeat(4, 1fr);
    }

    .pet-table {
        font-size: 13px;
    }

    .col-group,
    .col-price,
    .col-status {
        display: none;
    }

    .modal-card {
        width: 94vw;
        max-width: 94vw;
        margin: 0 auto;
    }

    .modal-body {
        padding: 20px 16px;
    }

    .modal-footer {
        padding: 12px 16px 16px;
    }

    .modal-overlay {
        padding: 16px 4vw;
    }

    /* 顶部操作按钮换行 */
    .header-actions {
        width: 100%;
        gap: 8px;
    }

    .header-actions .btn-add,
    .header-actions .btn-batch,
    .header-actions .btn-back-pets {
        flex: 1 1 calc(50% - 4px);
        min-width: 0;
        justify-content: center;
        padding: 10px 10px;
        font-size: 13px;
        white-space: nowrap;
    }

    .total-count-badge,
    .draft-count-badge {
        font-size: 12px;
        padding: 5px 12px;
    }

    /* 筛选栏窄屏纵向排列 + 可横向滚动 */
    .filter-bar {
        gap: 10px;
        padding: 12px;
        border-radius: 14px;
        margin-bottom: 14px;
    }

    .search-box {
        width: 100%;
        flex: 1 1 100%;
        min-width: 0;
    }

    .filter-group {
        width: 100%;
        min-width: 0;
    }

    .filter-attributes {
        width: 100%;
        min-width: 0;
        gap: 6px;
    }

    .attribute-buttons {
        flex-wrap: nowrap;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        max-width: 100%;
        padding-bottom: 4px;
    }

    .attribute-buttons .attr-btn {
        flex-shrink: 0;
    }

    .sort-buttons {
        width: 100%;
        flex-wrap: nowrap;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        padding-bottom: 4px;
    }

    .sort-buttons .btn-sort {
        flex-shrink: 0;
    }

    .btn-refresh {
        flex-shrink: 0;
    }

    /* 表格横向滚动 + 隐藏次要列（DOM 保留） */
    .table-wrapper {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        border-radius: 14px;
    }

    .pet-table {
        min-width: 560px;
    }

    .pet-table .col-thumb,
    .pet-table .col-stage,
    .pet-table .col-status {
        display: none;
    }

    /* 分组管理卡片单列 */
}

/* ======== 草稿箱模式样式（沿用主题） ======== */
.pet-manage-page.draft-mode .page-header {
    padding-bottom: 16px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25);
    margin-bottom: 18px;
}

.draft-mode .page-title {
    color: #1e293b;
    -webkit-text-fill-color: #1e293b;
}

.page-subtitle {
    font-size: 13px;
    color: #94a3b8;
    margin: 3px 0 0 0;
    font-weight: 500;
}

.btn-draft-add {
    background: #2563eb !important;
    border-color: #2563eb !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08) !important;
}

.btn-draft-add:hover {
    background: #1d4ed8 !important;
    border-color: #1d4ed8 !important;
    box-shadow: 0 2px 8px -2px rgba(37, 99, 235, 0.45) !important;
}

.draft-count-badge {
    display: inline-flex;
    align-items: center;
    height: 32px;
    padding: 0 14px;
    background: rgba(37, 99, 235, 0.08);
    border: 1px solid rgba(37, 99, 235, 0.2);
    border-radius: 9px;
    font-size: 13px;
    font-weight: 700;
    color: #2563eb;
    white-space: nowrap;
}

.filter-bar-draft {
    border-color: rgba(148, 163, 184, 0.22) !important;
    background: rgba(255, 255, 255, 0.82) !important;
}

.btn-back-pets {
    display: flex;
    align-items: center;
    gap: 4px;
    height: 38px;
    padding: 0 14px;
    border-radius: 10px;
    font-size: 13.5px;
    font-weight: 600;
    border: 1px solid rgba(148, 163, 184, 0.35);
    background: #fff;
    color: #475569;
    cursor: pointer;
    transition: all 0.16s ease;
    white-space: nowrap;
}

.btn-back-pets:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateX(-3px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

.draft-mode .table-wrapper {
    border-color: rgba(148, 163, 184, 0.22) !important;
    background: rgba(255, 255, 255, 0.82) !important;
}

.draft-mode .pet-table thead {
    background: rgba(241, 245, 249, 0.96) !important;
    border-bottom-color: rgba(148, 163, 184, 0.25) !important;
}

.draft-mode .pet-table th {
    color: #8494ab !important;
}

.draft-mode .pet-table tbody tr:hover {
    background: rgba(37, 99, 235, 0.05) !important;
}

.draft-mode .drag-handle:hover,
.draft-mode .pet-row:hover .drag-handle {
    color: #2563eb !important;
}

.draft-mode .btn-sort.active {
    background: #2563eb !important;
    box-shadow: 0 2px 8px -2px rgba(37, 99, 235, 0.5) !important;
}

.draft-mode .btn-sort:hover {
    border-color: #93c5fd !important;
    color: #2563eb !important;
    box-shadow: none !important;
}

/* Toast 提示 */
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
    from {
        opacity: 0;
        transform: translateX(-50%) translateY(-20px) scale(0.9);
    }
    to {
        opacity: 1;
        transform: translateX(-50%) translateY(0) scale(1);
    }
}

/* ======== 移动端卡片布局 ======== */
.mobile-card-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.mobile-empty {
    text-align: center;
    padding: 48px 16px;
    color: #94a3b8;
    font-size: 15px;
    font-weight: 600;
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.55) 0%, rgba(248, 250, 252, 0.5) 100%);
    border-radius: 16px;
    border: 2px solid rgba(37, 99, 235, 0.12);
}

.mobile-pet-card {
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.8) 0%, rgba(248, 250, 252, 0.75) 100%);
    border-radius: 16px;
    padding: 16px;
    border: 2px solid rgba(37, 99, 235, 0.12);
    backdrop-filter: blur(6px);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
    transition: all 0.2s ease;
}

.mobile-pet-card:active {
    background: rgba(255, 255, 255, 0.95);
}

.mobile-card-top {
    display: flex;
    gap: 12px;
    margin-bottom: 12px;
}

.mobile-card-thumb {
    width: 64px;
    height: 64px;
    border-radius: 12px;
    object-fit: cover;
    border: 2px solid rgba(37, 99, 235, 0.15);
    background: #f1f5f9;
    flex-shrink: 0;
}

.mobile-card-info {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.mobile-card-name-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.mobile-card-name {
    font-size: 16px;
    font-weight: 800;
    color: #1e293b;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 120px;
}

.mobile-card-attrs {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    align-items: center;
}

.mobile-card-meta {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.mobile-card-price {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 13px;
    font-weight: 600;
    color: #475569;
}

.mobile-card-actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    padding-top: 12px;
    border-top: 1px solid rgba(226, 232, 240, 0.6);
}

.mobile-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    min-height: 44px;
    padding: 8px 16px;
    border: none;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s ease;
    white-space: nowrap;
    flex: 1;
    min-width: 0;
}

.mobile-btn:active {
    transform: scale(0.96);
}

.mobile-btn-edit {
    color: #fff;
    background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
    box-shadow: 0 2px 8px rgba(6, 182, 212, 0.3);
}

.mobile-btn-online {
    color: #fff;
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3);
}

.mobile-btn-offline {
    color: #fff;
    background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%);
    box-shadow: 0 2px 8px rgba(6, 182, 212, 0.3);
}

.mobile-btn-draft,
.mobile-btn-complete,
.mobile-btn-finish {
    color: #2563eb;
    background: rgba(37, 99, 235, 0.08);
    border: 1px solid rgba(37, 99, 235, 0.3);
    box-shadow: none;
}

.mobile-btn-delete {
    color: #fff;
    background: linear-gradient(135deg, #f87171 0%, #ef4444 100%);
    box-shadow: 0 2px 8px rgba(248, 113, 113, 0.3);
}

.mobile-btn-complete {
    color: #ffffff;
    background: #2563eb;
    border-color: #2563eb;
    box-shadow: 0 2px 8px -3px rgba(37, 99, 235, 0.6);
}

.mobile-btn-finish {
    color: #ffffff;
    background: #2563eb;
    border-color: #2563eb;
    box-shadow: 0 2px 8px -3px rgba(37, 99, 235, 0.6);
}

/* 草稿箱模式下移动端卡片样式 */
.draft-mode .mobile-pet-card {
    border-color: rgba(148, 163, 184, 0.22);
    background: #ffffff;
}

.draft-mode .mobile-empty {
    border-color: rgba(148, 163, 184, 0.25);
    background: #f8fafc;
}

/* ======== 小屏（<=480px）微调 ======== */
@media (max-width: 480px) {
    .page-title {
        font-size: 20px;
    }

    .page-subtitle {
        font-size: 12px;
    }

    .header-actions .btn-add,
    .header-actions .btn-batch,
    .header-actions .btn-back-pets {
        padding: 9px 8px;
        font-size: 12px;
    }

    .total-count-badge,
    .draft-count-badge {
        font-size: 11px;
        padding: 4px 10px;
    }

    .filter-bar {
        padding: 10px;
        gap: 8px;
    }

    .filter-label {
        font-size: 12px;
    }

    .search-input {
        font-size: 13px;
        padding: 8px 12px;
    }

    .attr-btn {
        padding: 5px 10px;
        font-size: 12px;
    }

    .attr-icon-btn {
        width: 34px;
        height: 34px;
    }

    .btn-sort,
    .btn-refresh {
        padding: 7px 10px;
        font-size: 12px;
    }

    .mobile-pet-card {
        padding: 12px;
    }

    .mobile-card-thumb {
        width: 56px;
        height: 56px;
    }

    .mobile-card-name {
        font-size: 15px;
        max-width: 100px;
    }

    .mobile-btn {
        padding: 8px 10px;
        font-size: 13px;
    }

    .modal-card {
        width: 94vw;
        max-width: 94vw;
    }

    .modal-body {
        padding: 16px 12px;
    }

    .modal-footer {
        padding: 10px 12px 14px;
        flex-wrap: wrap;
    }
}
.drawer-head {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 20px 24px 16px;
    background: #ffffff;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
}

.drawer-head-main {
    flex: 1;
    min-width: 0;
}

.drawer-title {
    margin: 0;
    font-size: 18px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: 0.3px;
}

.drawer-sub {
    margin: 6px 0 0;
    font-size: 12.5px;
    line-height: 1.6;
    color: #8494ab;
}

.drawer-close {
    width: 32px;
    height: 32px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background: #f8fafc;
    color: #64748b;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.18s ease;
    flex-shrink: 0;
}

.drawer-close:hover {
    background: rgba(239, 68, 68, 0.08);
    border-color: rgba(239, 68, 68, 0.35);
    color: #ef4444;
}

.drawer-body {
    flex: 1;
    overflow-y: auto;
    padding: 16px 24px 28px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    scrollbar-width: thin;
}

.drawer-body::-webkit-scrollbar {
    width: 8px;
}

.drawer-body::-webkit-scrollbar-thumb {
    background: rgba(148, 163, 184, 0.4);
    border-radius: 4px;
}

.drawer-foot {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    padding: 14px 24px;
    background: #ffffff;
    border-top: 1px solid rgba(148, 163, 184, 0.18);
    box-shadow: 0 -8px 20px -18px rgba(15, 23, 42, 0.5);
}

/* 类型切换 */
.type-picker {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding: 5px;
    background: rgba(255, 255, 255, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 14px;
    flex-shrink: 0;
}

.type-chip {
    flex: 1 1 auto;
    min-width: 84px;
    height: 34px;
    border: 1px solid transparent;
    border-radius: 10px;
    background: transparent;
    color: #64748b;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s ease;
}

.type-chip:hover {
    background: rgba(37, 99, 235, 0.08);
    color: #2563eb;
}

.type-chip.active {
    background: linear-gradient(135deg, #4f9dff 0%, #2563eb 100%);
    color: #ffffff;
    box-shadow: 0 6px 16px -6px rgba(37, 99, 235, 0.7);
}

/* 分区卡片 */
.form-block {
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.18);
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 10px 24px -20px rgba(15, 23, 42, 0.5);
    /* 关键：防止 flex 容器高度不足时被压缩裁切内容 */
    flex-shrink: 0;
}

.block-head {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 16px;
    font-size: 13.5px;
    font-weight: 800;
    color: #1e293b;
    background: linear-gradient(90deg, rgba(59, 130, 246, 0.08), rgba(59, 130, 246, 0));
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.block-index {
    font-size: 11px;
    font-weight: 800;
    color: #3b82f6;
    background: rgba(59, 130, 246, 0.12);
    border-radius: 6px;
    padding: 2px 6px;
    letter-spacing: 0.5px;
}

.block-optional {
    margin-left: auto;
    font-size: 11px;
    font-weight: 600;
    color: #a8b4c6;
    letter-spacing: 0.5px;
}

.block-body {
    padding: 14px 16px 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.field {
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
}

.field-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
}

.field-label {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12.5px;
    font-weight: 700;
    color: #5b6b82;
    letter-spacing: 0.2px;
}

.field-label i {
    color: #ef4444;
    font-style: normal;
}

.field-tip {
    font-size: 10.5px;
    font-weight: 600;
    color: #f59e0b;
    background: rgba(245, 158, 11, 0.12);
    border-radius: 5px;
    padding: 1px 6px;
}

.field-input,
.field-textarea {
    width: 100%;
    padding: 0 12px;
    height: 36px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: rgba(248, 250, 252, 0.9);
    color: #1e293b;
    font-size: 13px;
    font-weight: 500;
    outline: none;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
}

.field-textarea {
    height: auto;
    padding: 10px 12px;
    line-height: 1.6;
    resize: vertical;
    font-family: inherit;
}

.field-input:focus,
.field-textarea:focus {
    border-color: #3b82f6;
    background: #ffffff;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.field-input::placeholder,
.field-textarea::placeholder {
    color: #a8b4c6;
    font-weight: 500;
}

.image-input-row {
    display: flex;
    gap: 8px;
    align-items: center;
}

.mini-upload {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    height: 36px;
    padding: 0 12px;
    border-radius: 10px;
    border: 1px dashed rgba(59, 130, 246, 0.5);
    background: rgba(59, 130, 246, 0.06);
    color: #2563eb;
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    white-space: nowrap;
    flex-shrink: 0;
    transition: all 0.18s ease;
}

.mini-upload:hover,
.mini-upload.drag-over {
    background: rgba(59, 130, 246, 0.14);
    border-style: solid;
}

.mini-upload input {
    display: none;
}

.image-preview {
    margin-top: 8px;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(148, 163, 184, 0.22);
    background: #f1f5f9;
    width: 100%;
    max-width: 220px;
    aspect-ratio: 1 / 1;
    display: flex;
    align-items: center;
    justify-content: center;
}

.image-preview.small {
    max-width: 140px;
}

.image-preview .preview-img {
    width: 100%;
    height: 100%;
    object-fit: contain;
}

/* 属性选择 */
.attr-select-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(84px, 1fr));
    gap: 7px;
}

.attr-select-btn {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: flex-start;
    gap: 5px;
    height: 34px;
    padding: 0 9px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background: #f8fafc;
    color: #64748b;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.16s ease;
    white-space: nowrap;
    overflow: hidden;
}

.attr-select-btn:hover {
    border-color: #93c5fd;
    color: #2563eb;
    transform: none;
    box-shadow: none;
}

.attr-select-btn.selected {
    border-color: #3b82f6;
    background: rgba(59, 130, 246, 0.1);
    color: #2563eb;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.14);
}

.attr-select-icon {
    width: 18px;
    height: 18px;
    object-fit: contain;
}

/* 种族值 */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
}

.stat-field {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 8px;
    border-radius: 10px;
    background: rgba(248, 250, 252, 0.9);
    border: 1px solid rgba(148, 163, 184, 0.22);
}

.stat-name {
    font-size: 11.5px;
    font-weight: 700;
    color: #8494ab;
    flex-shrink: 0;
}

.stat-input {
    height: 28px;
    padding: 0 6px;
    text-align: center;
    font-weight: 700;
    border: none;
    background: transparent;
}

.stat-input:focus {
    box-shadow: none;
    background: rgba(59, 130, 246, 0.08);
}

.stat-total-inline {
    margin-left: auto;
    font-size: 11px;
    font-weight: 700;
    color: #3b82f6;
    background: rgba(59, 130, 246, 0.1);
    border-radius: 6px;
    padding: 1px 7px;
}

/* 自定义分组 */
.custom-group-panel {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 12px;
    border-radius: 12px;
    background: rgba(59, 130, 246, 0.05);
    border: 1px dashed rgba(59, 130, 246, 0.3);
}

.color-picker-row {
    display: flex;
    align-items: center;
    gap: 10px;
}

.preset-colors {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
}

.preset-color-btn {
    width: 24px;
    height: 24px;
    border-radius: 7px;
    border: 2px solid rgba(255, 255, 255, 0.9);
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.2);
    cursor: pointer;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.preset-color-btn:hover {
    transform: scale(1.12);
}

.preset-color-btn.selected {
    border-color: #1e293b;
    transform: scale(1.2);
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.3);
}

.filter-group-select {
    width: 150px;
}

@media (max-width: 768px) {

    .drawer-head {
        padding: 16px 16px 12px;
    }

    .drawer-body {
        padding: 12px 14px 22px;
    }

    .drawer-foot {
        padding: 12px 14px;
    }

    .field-grid {
        grid-template-columns: 1fr;
    }

    .stats-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .filter-group-select {
        width: 130px;
    }
}
/* ═════════ 添加/编辑弹窗（居中） ═════════ */
.form-modal {
    max-width: 940px;
    max-height: 88vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    border-width: 1px;
    border-color: rgba(148, 163, 184, 0.25);
    animation: modalIn 0.28s cubic-bezier(0.22, 0.8, 0.3, 1);
}

.form-modal .drawer-head {
    padding: 16px 22px 14px;
    background: #ffffff;
    border-bottom: 1px solid rgba(148, 163, 184, 0.18);
    flex-shrink: 0;
}

.form-modal .drawer-body {
    flex: 1;
    min-height: 0;
    max-height: none;
    padding: 16px 22px 20px;
    background: #f7f9fc;
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.form-modal .drawer-foot {
    flex-shrink: 0;
    padding: 12px 22px;
    background: #ffffff;
    border-top: 1px solid rgba(148, 163, 184, 0.18);
}

.form-modal .type-picker {
    background: #ffffff;
}

@media (max-width: 768px) {
    .form-modal {
        max-height: 92vh;
        max-width: 96vw;
        border-radius: 16px;
    }

    .form-modal .drawer-head {
        padding: 12px 14px;
    }

    .form-modal .drawer-body {
        padding: 12px 14px 16px;
        gap: 10px;
    }

    .form-modal .drawer-foot {
        padding: 10px 14px;
        gap: 8px;
    }

    .form-modal .drawer-foot > button {
        flex: 1 1 0;
        min-width: 0;
        justify-content: center;
        padding: 0 8px;
        font-size: 13px;
    }

    .type-picker {
        display: flex;
        flex-wrap: nowrap;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        gap: 6px;
        padding-bottom: 4px;
    }

    .type-picker::-webkit-scrollbar {
        height: 0;
    }

    .type-picker > * {
        flex: 0 0 auto;
    }

    .field-grid {
        grid-template-columns: 1fr;
        gap: 8px;
    }

    .attr-select-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
    }

    .attr-select-btn {
        height: 32px;
        padding: 0 7px;
        font-size: 11.5px;
    }

    /* 批量导入：窄屏横向滚动，避免列挤压 */
    .modal-batch {
        max-width: 96vw;
    }

    .modal-batch .batch-body {
        max-height: 66vh;
        padding: 12px 12px 4px;
        overflow-x: hidden;
    }

    .batch-table {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        padding-bottom: 4px;
    }

    .batch-row {
        min-width: 660px;
    }

    .batch-toolbar {
        flex-wrap: wrap;
        gap: 8px;
    }

    .batch-field {
        flex: 1 1 130px;
    }

    .batch-field .form-input {
        width: 100%;
    }

    .batch-toolbar-actions {
        width: 100%;
        display: flex;
        gap: 8px;
    }

    .batch-toolbar-actions .batch-tool-btn {
        flex: 1 1 0;
    }

    .modal-batch .modal-footer {
        flex-wrap: wrap;
        gap: 8px;
        padding: 10px 12px;
    }
}

/* ═════════ 批量导入弹窗优化 ═════════ */
.modal-batch {
    max-width: 1020px;
    border-width: 1px;
    border-color: rgba(148, 163, 184, 0.25);
}

.modal-batch .modal-header {
    background: linear-gradient(120deg, #eff6ff 0%, #e6f0fe 100%);
    border-bottom: 1px solid rgba(148, 163, 184, 0.2);
    padding: 16px 22px;
}

.modal-batch .modal-title {
    color: #1e293b;
    letter-spacing: 0.3px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
}

.modal-batch .modal-close {
    border: 1px solid rgba(148, 163, 184, 0.3);
    background: #ffffff;
    color: #64748b;
    width: 30px;
    height: 30px;
}

.modal-batch .modal-close:hover {
    background: rgba(239, 68, 68, 0.1);
    border-color: rgba(239, 68, 68, 0.4);
    color: #ef4444;
    transform: none;
    box-shadow: none;
}

.modal-batch .batch-body {
    max-height: 64vh;
    padding: 16px 22px 4px;
    display: flex;
    flex-direction: column;
    gap: 12px;
}

/* 拖放区 */
.batch-dropzone {
    padding: 18px 16px;
    border-radius: 14px;
    border: 1.5px dashed rgba(59, 130, 246, 0.4);
    background:
        radial-gradient(circle at 50% 0%, rgba(59, 130, 246, 0.1), rgba(59, 130, 246, 0) 70%),
        #f8fbff;
    gap: 4px;
}

.batch-dropzone.drag-over {
    border-style: solid;
    border-color: #2563eb;
    background: rgba(37, 99, 235, 0.08);
    transform: scale(1.005);
    box-shadow: 0 10px 30px -18px rgba(37, 99, 235, 0.8);
}

.batch-drop-icon {
    width: 44px;
    height: 44px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, #4f9dff, #2563eb);
    color: #ffffff;
    box-shadow: 0 8px 18px -10px rgba(37, 99, 235, 0.9);
    margin-bottom: 4px;
}

.batch-drop-text {
    font-size: 14px;
    color: #1e293b;
}

.batch-drop-sub {
    font-size: 11.5px;
    color: #94a3b8;
}

.batch-drop-actions {
    margin-top: 10px;
    gap: 8px;
}

.modal-batch .upload-btn {
    height: 32px;
    padding: 0 14px;
    border-radius: 9px;
    border: 1px solid rgba(59, 130, 246, 0.35);
    background: #ffffff;
    color: #2563eb;
    font-size: 12.5px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    cursor: pointer;
    transition: all 0.18s ease;
}

.modal-batch .upload-btn:hover {
    background: rgba(37, 99, 235, 0.08);
    border-color: #2563eb;
}

/* 工具条 */
.batch-toolbar {
    margin: 0;
    padding: 10px 12px;
    border-radius: 12px;
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.22);
    gap: 10px;
    align-items: flex-end;
}

.batch-field {
    font-size: 11px;
    color: #8494ab;
    letter-spacing: 0.3px;
    gap: 5px;
}

.batch-field .form-input {
    width: 128px;
    height: 32px;
    padding: 0 10px;
    border-radius: 9px;
    font-size: 12.5px;
}

.batch-tool-btn {
    height: 32px;
    padding: 0 12px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    color: #475569;
    font-size: 12px;
    background: #f8fafc;
}

.batch-tool-btn:hover {
    border-color: #93c5fd;
    color: #2563eb;
    background: rgba(37, 99, 235, 0.06);
}

/* 列表 */
.batch-table {
    gap: 5px;
}

.batch-table-head,
.batch-row {
    grid-template-columns: 52px minmax(140px, 1.3fr) minmax(150px, 1.5fr) minmax(110px, 1fr) 108px 78px 32px;
    gap: 8px;
}

.batch-table-head {
    position: sticky;
    top: 0;
    z-index: 2;
    padding: 6px 10px;
    border-radius: 9px;
    background: rgba(241, 245, 249, 0.96);
    backdrop-filter: blur(6px);
    font-size: 11px;
    font-weight: 700;
    color: #8494ab;
    letter-spacing: 0.4px;
}

.batch-item {
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 12px;
    background: #ffffff;
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.batch-item:hover {
    border-color: rgba(96, 165, 250, 0.5);
    box-shadow: 0 6px 16px -12px rgba(37, 99, 235, 0.6);
}

.batch-row {
    padding: 7px 10px;
}

.batch-row:hover {
    background: #f8fafc;
}

.batch-thumb {
    width: 40px;
    height: 40px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.28);
    background:
        radial-gradient(circle at 50% 20%, #ffffff, rgba(255, 255, 255, 0) 70%),
        #eef4ff;
}

.batch-name-input,
.batch-mini-input {
    height: 32px;
    padding: 0 10px;
    border-radius: 9px;
    font-size: 12.5px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    background: rgba(248, 250, 252, 0.9);
}

.batch-name-input:focus,
.batch-mini-input:focus {
    border-color: #3b82f6;
    background: #ffffff;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12);
    outline: none;
}

.batch-status {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    height: 22px;
    padding: 0 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
}

.batch-status.st-pending {
    background: rgba(148, 163, 184, 0.14);
    color: #64748b;
}

.batch-status.st-uploading,
.batch-status.st-saving {
    background: rgba(59, 130, 246, 0.12);
    color: #2563eb;
}

.batch-status.st-done {
    background: rgba(34, 197, 94, 0.12);
    color: #15803d;
}

.batch-status.st-error {
    background: rgba(239, 68, 68, 0.12);
    color: #dc2626;
}

.batch-remove {
    width: 24px;
    height: 24px;
    border-radius: 7px;
}

.batch-remove:hover {
    background: rgba(239, 68, 68, 0.1);
    color: #ef4444;
}

.batch-attr-panel {
    padding: 10px 12px;
    background: #f8fafc;
    border-top: 1px dashed rgba(148, 163, 184, 0.25);
}

.batch-empty {
    padding: 26px 16px;
    border-radius: 12px;
    border: 1px dashed rgba(148, 163, 184, 0.3);
    background: #fafcff;
    font-size: 12.5px;
}

.modal-batch .modal-footer {
    padding: 12px 22px;
    background: #ffffff;
    border-top: 1px solid rgba(148, 163, 184, 0.18);
    align-items: center;
    gap: 10px;
}

.batch-progress {
    margin-right: auto;
    font-size: 12px;
    font-weight: 700;
    color: #2563eb;
    background: rgba(59, 130, 246, 0.1);
    border-radius: 999px;
    padding: 4px 12px;
}

/* ═════════ 移动端精灵卡片紧凑化 ═════════ */
.mobile-card-list {
    gap: 8px;
}

.mobile-pet-card {
    padding: 11px 12px;
    border-radius: 13px;
    border-width: 1px;
    background: #ffffff;
    box-shadow: 0 8px 18px -18px rgba(15, 23, 42, 0.55);
}

.mobile-card-top {
    gap: 10px;
    margin-bottom: 7px;
}

.mobile-card-thumb {
    width: 50px;
    height: 50px;
    border-radius: 10px;
    border-width: 1px;
}

.mobile-card-info {
    gap: 4px;
}

.mobile-card-name {
    font-size: 14.5px;
    max-width: 46vw;
}

.mobile-card-meta {
    gap: 8px;
    font-size: 11.5px;
}

.mobile-card-actions {
    padding-top: 7px;
    gap: 6px;
    border-top-color: rgba(226, 232, 240, 0.7);
}

.mobile-btn {
    min-height: 32px;
    padding: 0 11px;
    font-size: 12.5px;
    border-radius: 8px;
    gap: 3px;
}

@media (max-width: 480px) {
    .mobile-pet-card {
        padding: 10px;
    }

    .mobile-card-thumb {
        width: 46px;
        height: 46px;
    }

    .mobile-btn {
        min-height: 30px;
        padding: 0 9px;
        font-size: 12px;
    }
}
</style>
