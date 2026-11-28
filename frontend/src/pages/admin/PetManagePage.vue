<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, watch, computed, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPets, getGroups, createPet, updatePet, deletePet, togglePetActive, batchActivatePets, batchDeactivatePets, renameGroup, deleteGroup, batchUpdateSortOrder, uploadImage } from '@/api'
import Sortable from 'sortablejs'
import type { Pet } from '@/types'
import { getGroupColor as getGroupColorUtil, saveGroupColor, initGroupColors } from '@/utils/constants/groupColors'
import { getAttributeIconPath } from '@/utils/constants/attributeIcons'
import AppIcon from '@/components/ui/AppIcon.vue'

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
    abilities: string[]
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
    abilities: [],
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
const groupFilterOptions = computed(() => [{ value: '', label: '全部分组' }, ...groupOptions.value])
const categoryOptions = computed(() => CATEGORIES.map(c => ({ value: c, label: c })))
const stageSelectOptions = computed(() => stageOptions.map(s => ({ value: s, label: s })))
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
const filterGroup = ref<string | null>(null)
const filterAttribute = ref<string | null>(null)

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
const editingPricePetId = ref<number | null>(null)
const editingPriceValue = ref('')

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
const editingGroupName = ref<string | null>(null)
const editingGroupNewName = ref('')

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
    if (filterGroup.value) {
        result = result.filter(p => p.group === filterGroup.value)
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
        if (sortBy.value === 'price') {
            va = a.price
            vb = b.price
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
    formData.abilities = pet.abilities ? [...pet.abilities] : []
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
    formData.abilities = pet.abilities ? [...pet.abilities] : []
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
                abilities: [],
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
            abilities: formData.abilities.filter(a => a.trim()),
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
            const abilities = formData.abilities.filter(a => a.trim())
            if (abilities.length) payload.abilities = abilities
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
                abilities: formData.abilities.filter(a => a.trim()),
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

// 内联编辑价格 - 开始编辑
function startEditPrice(pet: Pet) {
    editingPricePetId.value = pet.id
    editingPriceValue.value = String(pet.price)
}

// 内联编辑价格 - 保存
async function saveEditPrice(pet: Pet) {
    const value = editingPriceValue.value
    
    // 如果值为空或没有修改，直接退出
    if (value === '' || value === null || value === undefined) {
        editingPricePetId.value = null
        editingPriceValue.value = ''
        return
    }
    
    // 解析价格
    let newPrice: number
    if (typeof value === 'number') {
        newPrice = value
    } else {
        // 先尝试直接转换，再parseInt
        const numValue = Number(value)
        newPrice = isNaN(numValue) ? parseInt(value, 10) : numValue
    }
    
    // 验证价格有效性
    if (isNaN(newPrice) || newPrice < 0 || !isFinite(newPrice)) {
        editingPricePetId.value = null
        editingPriceValue.value = ''
        return
    }
    
    try {
        await updatePet(pet.id, { price: newPrice })
        pet.price = newPrice
        showToast('价格更新成功', 'success')
    } catch (err) {
        showToast('价格更新失败', 'error')
        console.error('更新价格失败:', err)
    } finally {
        editingPricePetId.value = null
        editingPriceValue.value = ''
    }
}

// 内联编辑价格 - 取消编辑
function cancelEditPrice() {
    editingPricePetId.value = null
    editingPriceValue.value = ''
}

// 内联编辑价格 - 按回车键保存
function handlePriceKeydown(pet: Pet, event: KeyboardEvent) {
    if (event.key === 'Enter') {
        saveEditPrice(pet)
    } else if (event.key === 'Escape') {
        cancelEditPrice()
    }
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

function addAbility() {
    formData.abilities.push('')
}

function removeAbility(index: number) {
    formData.abilities.splice(index, 1)
}

function updateAbility(index: number, value: string) {
    formData.abilities[index] = value
}

function handleGroupSelect(e: Event) {
    const target = e.target as HTMLSelectElement
    const value = target.value
    if (value === '__custom__') {
        formData.is_custom_group = true
        formData.group = ''
    } else {
        formData.is_custom_group = false
        formData.group = value
        formData.custom_group = ''
    }
}

async function updateGroupColor(group: string, color: string) {
    try {
        await saveGroupColor(group, color)
        showToast(`分组 "${group}" 颜色已更新`, 'success')
    } catch (error) {
        showToast('颜色更新失败', 'error')
    }
}

function startRenameGroup(group: string) {
    editingGroupName.value = group
    editingGroupNewName.value = group
}

function cancelRenameGroup() {
    editingGroupName.value = null
    editingGroupNewName.value = ''
}

async function submitRenameGroup(oldName: string) {
    const newName = editingGroupNewName.value.trim()
    if (!newName || newName === oldName) {
        editingGroupName.value = null
        return
    }
    try {
        await renameGroup(oldName, newName)
        showToast(`分组已重命名为 "${newName}"`, 'success')
        editingGroupName.value = null
        await loadPets()
        await loadGroups()
    } catch (err: any) {
        const msg = err?.response?.data?.detail || '重命名失败'
        showToast(msg, 'error')
    }
}

function handleRenameKeydown(oldName: string, event: KeyboardEvent) {
    if (event.key === 'Enter') {
        submitRenameGroup(oldName)
    } else if (event.key === 'Escape') {
        cancelRenameGroup()
    }
}

// ======== 删除分组 ========
const deletingGroupName = ref<string | null>(null)
const groupDeleteSubmitting = ref(false)

function confirmDeleteGroup(group: string) {
    deletingGroupName.value = group
}

function cancelDeleteGroup() {
    deletingGroupName.value = null
}

async function handleDeleteGroup() {
    const group = deletingGroupName.value
    if (!group || groupDeleteSubmitting.value) return
    groupDeleteSubmitting.value = true
    try {
        const result = await deleteGroup(group, '草稿')
        showToast(result?.message || `分组 "${group}" 已删除`, 'success')
        deletingGroupName.value = null
        await loadPets()
        await loadGroups()
    } catch (err: any) {
        showToast(err?.response?.data?.detail || '删除分组失败', 'error')
    } finally {
        groupDeleteSubmitting.value = false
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
                <span class="filter-label">分组</span>
                <select
                    :value="filterGroup || ''"
                    @change="filterGroup = ($event.target as HTMLSelectElement).value || null"
                    class="filter-select"
                >
                    <option value="">全部分组</option>
                    <option v-for="g in groups" :key="g" :value="g">{{ g }}</option>
                </select>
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
                    :class="{ active: sortBy === 'price' }"
                    @click="toggleSortBy('price')"
                    :title="'按价格' + (sortBy === 'price' ? (sortOrder === 'asc' ? '升序' : '降序') : '排序')"
                >
                    <AppIcon name="coin" :size="14" /> 价格{{ sortBy === 'price' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
                </button>
            </div>
        </div>

        <div class="group-color-manager" v-if="!showDraftOnly">
            <h3 class="section-title-text"><AppIcon name="folder-open" :size="16" /> 分组管理</h3>
            <div class="color-cards-grid">
                <div v-for="group in groups" :key="group" class="color-card">
                    <div class="color-card-header">
                        <span
                            class="color-preview"
                            :style="{ background: getGroupColor(group) }"
                        ></span>
                        <span
                            v-if="editingGroupName !== group"
                            class="group-name group-name-editable"
                            @dblclick="startRenameGroup(group)"
                            :title="'双击改名'"
                        >{{ group }}</span>
                        <input
                            v-else
                            v-model="editingGroupNewName"
                            type="text"
                            class="group-rename-input"
                            @keydown="handleRenameKeydown(group, $event)"
                            @blur="submitRenameGroup(group)"
                            ref="groupRenameInput"
                        />
                        <button
                            v-if="editingGroupName !== group"
                            class="btn-rename-group"
                            @click="startRenameGroup(group)"
                            title="重命名分组"
                        ><AppIcon name="pencil" :size="14" /></button>
                        <button
                            v-if="editingGroupName !== group && group !== '草稿'"
                            class="btn-delete-group"
                            @click="confirmDeleteGroup(group)"
                            title="删除分组（组内精灵移入草稿箱）"
                        ><AppIcon name="trash" :size="14" /></button>
                    </div>
                    <div class="color-card-body">
                        <input
                            type="color"
                            :value="getGroupColor(group)"
                            @input="updateGroupColor(group, ($event.target as HTMLInputElement).value)"
                            class="color-picker-small"
                        />
                        <span class="color-hex">{{ getGroupColor(group) }}</span>
                    </div>
                </div>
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
                                价格:
                                <input
                                    v-if="editingPricePetId === pet.id"
                                    v-model="editingPriceValue"
                                    type="number"
                                    min="0"
                                    class="price-input mobile-price-input"
                                    @keydown="handlePriceKeydown(pet, $event)"
                                    @blur="saveEditPrice(pet)"
                                />
                                <span
                                    v-else
                                    class="price-tag editable"
                                    @click="startEditPrice(pet)"
                                >{{ pet.price }}</span>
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
                        <th class="col-price">价格</th>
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
                            <div class="price-cell">
                                <input
                                    v-if="editingPricePetId === pet.id"
                                    v-model="editingPriceValue"
                                    type="number"
                                    min="0"
                                    class="price-input"
                                    @keydown="handlePriceKeydown(pet, $event)"
                                    @blur="saveEditPrice(pet)"
                                    ref="priceInput"
                                />
                                <span
                                    v-else
                                    class="price-tag editable"
                                    @click="startEditPrice(pet)"
                                >
                                    {{ pet.price }}
                                </span>
                            </div>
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
                            <label class="batch-field">
                                <span>统一阶段</span>
                                <select v-model="batchDefaultStage" class="form-input">
                                    <option v-for="s in stageOptions" :key="s" :value="s">{{ s }}</option>
                                </select>
                            </label>
                            <label class="batch-field">
                                <span>统一价格</span>
                                <input v-model.number="batchDefaultPrice" type="number" min="0" class="form-input" />
                            </label>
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
                                <span class="col-price">价格</span>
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
                                    <div class="col-price">
                                        <input v-model.number="item.price" type="number" min="0" class="form-input batch-mini-input" :disabled="item.status === 'done'" />
                                    </div>
                                    <div class="col-stage">
                                        <select v-model="item.stage" class="form-input batch-mini-input" :disabled="item.status === 'done'">
                                            <option v-for="s in stageOptions" :key="s" :value="s">{{ s }}</option>
                                        </select>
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
        <div v-if="showFormModal" class="modal-overlay">
            <div class="modal-card">
                <div class="modal-header">
                    <h3 class="modal-title">{{ formTitle }}</h3>
                    <button class="modal-close" @click="closeFormModal"><AppIcon name="x" :size="18" /></button>
                </div>
                <div class="modal-body">
                    <div class="form-group">
                        <label class="form-label">精灵名称</label>
                        <input
                            v-model="formData.name"
                            type="text"
                            placeholder="请输入精灵名称"
                            class="form-input"
                        />
                    </div>

                    <div class="form-group">
                        <label class="form-label">精灵图片 URL</label>
                        <input
                            v-model="formData.image_url"
                            type="text"
                            placeholder="请输入图片地址"
                            class="form-input"
                        />
                        <div v-if="formData.image_url" class="image-preview">
                            <img :src="getFullUrl(formData.image_url)" alt="预览" class="preview-img" />
                        </div>
                        <div class="upload-row">
                            <label
                                class="upload-btn"
                                :class="{ uploading, 'drag-over': isDragOver }"
                                @dragover="handleDragOver"
                                @dragleave="handleDragLeave"
                                @drop="handleDrop"
                            >
                                <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" @change="handleFileSelect" />
                                <span v-if="uploadProgress">{{ uploadProgress }}</span>
                                <span v-else-if="isDragOver"><AppIcon name="folder-open" :size="16" /> 释放以上传图片</span>
                                <span v-else><AppIcon name="folder" :size="16" /> 本地选择图片（或拖拽至此）</span>
                            </label>
                        </div>
                    </div>

                    <div class="form-group">
                        <label class="form-label">精灵属性（多选）</label>
                        <div class="attr-select-grid">
                            <button
                                v-for="attr in ATTRIBUTES"
                                :key="attr"
                                class="attr-select-btn"
                                :class="{ selected: formData.attributes.includes(attr) }"
                                @click="toggleAttribute(attr)"
                            >
                                <img :src="getAttributeIconPath(attr)" :alt="attr" class="attr-select-icon" />
                                <span>{{ attr }}</span>
                            </button>
                        </div>
                    </div>

                    <div class="form-group">
                        <label class="form-label">购买价格</label>
                        <input
                            v-model.number="formData.price"
                            type="number"
                            placeholder="请输入价格"
                            class="form-input"
                            min="0"
                            step="1"
                        />
                    </div>

                    <div class="form-group">
                        <label class="form-label">阶段</label>
                        <select v-model="formData.stage" class="form-input">
                            <option v-for="s in stageOptions" :key="s" :value="s">{{ s }}</option>
                        </select>
                    </div>

                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">图鉴编号</label>
                            <input
                                v-model="formData.dex_number"
                                type="text"
                                placeholder="如 021"
                                class="form-input"
                            />
                        </div>
                        <div class="form-group">
                            <label class="form-label">登场赛季</label>
                            <input
                                v-model="formData.season"
                                type="text"
                                placeholder="如 S2"
                                class="form-input"
                            />
                        </div>
                    </div>

                    <div class="form-group">
                        <label class="form-label">精灵类型</label>
                        <select v-model="formData.category" class="form-input">
                            <option value="普通精灵">普通精灵</option>
                            <option value="奇遇精灵">奇遇精灵</option>
                            <option value="传说精灵">传说精灵</option>
                            <option value="战令精灵">战令精灵</option>
                            <option value="活动精灵">活动精灵</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label class="form-label">精灵描述</label>
                        <textarea
                            v-model="formData.description"
                            placeholder="请输入精灵描述"
                            class="form-textarea"
                            rows="3"
                        ></textarea>
                    </div>

                    <div class="form-group">
                        <label class="form-label">
                            能力特点
                            <button type="button" class="add-ability-btn" @click="addAbility" title="添加特点">+</button>
                        </label>
                        <div class="abilities-list-edit">
                            <div v-for="(ability, index) in formData.abilities" :key="index" class="ability-item">
                                <input
                                    type="text"
                                    :value="ability"
                                    @input="updateAbility(index, ($event.target as HTMLInputElement).value)"
                                    placeholder="输入能力特点..."
                                    class="form-input ability-input"
                                />
                                <button type="button" class="remove-ability-btn" @click="removeAbility(index)" title="删除"><AppIcon name="x" :size="14" /></button>
                            </div>
                            <p v-if="formData.abilities.length === 0" class="no-abilities-hint">暂无能力特点，点击 + 添加</p>
                        </div>
                    </div>

                    <div class="form-group">
                        <label class="form-label">分组选择</label>
                        <select
                            :value="formData.is_custom_group ? '__custom__' : formData.group"
                            @change="handleGroupSelect"
                            class="form-input"
                        >
                            <option value="" disabled>请选择分组</option>
                            <option v-for="g in groups" :key="g" :value="g">{{ g }}</option>
                            <option value="__custom__">自定义分组...</option>
                        </select>
                        <input
                            v-if="formData.is_custom_group"
                            v-model="formData.custom_group"
                            type="text"
                            placeholder="输入自定义分组名称"
                            class="form-input custom-group-input"
                        />
                        <div v-if="formData.is_custom_group" class="color-picker-section">
                            <label class="form-label">组别颜色</label>
                            <div class="color-picker-row">
                                <input
                                    type="color"
                                    v-model="formData.custom_group_color"
                                    class="color-input-native"
                                />
                                <span
                                    class="color-preview-dot"
                                    :style="{ background: formData.custom_group_color }"
                                ></span>
                                <span class="color-hex-text">{{ formData.custom_group_color }}</span>
                            </div>
                            <div class="preset-colors">
                                <button
                                    v-for="c in PRESET_COLORS"
                                    :key="c"
                                    class="preset-color-btn"
                                    :class="{ selected: formData.custom_group_color === c }"
                                    :style="{ background: c }"
                                    @click="formData.custom_group_color = c"
                                    :title="c"
                                ></button>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button class="btn-cancel" @click="closeFormModal">取消</button>
                    <button
                        class="btn-draft"
                        :disabled="formSubmitting || !formData.name.trim()"
                        @click="handleSaveDraft"
                    >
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
                </div>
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

        <!-- 删除分组确认弹窗 -->
        <div v-if="deletingGroupName" class="modal-overlay">
            <div class="modal-card modal-confirm">
                <div class="modal-header modal-header-danger">
                    <h3 class="modal-title">删除分组</h3>
                    <button class="modal-close" @click="cancelDeleteGroup"><AppIcon name="x" :size="18" /></button>
                </div>
                <div class="modal-body confirm-body">
                    <div class="confirm-icon"><AppIcon name="folder-open" :size="44" /></div>
                    <p class="confirm-text">
                        确定删除分组 <strong>"{{ deletingGroupName }}"</strong> 吗？
                    </p>
                    <p class="confirm-hint">该分组下的精灵会全部移入「草稿箱」，不会丢失</p>
                </div>
                <div class="modal-footer">
                    <button class="btn-cancel" @click="cancelDeleteGroup">取消</button>
                    <button
                        class="btn-save btn-danger"
                        :disabled="groupDeleteSubmitting"
                        @click="handleDeleteGroup"
                    >
                        <span v-if="groupDeleteSubmitting" class="btn-spinner"></span>
                        {{ groupDeleteSubmitting ? '删除中...' : '确认删除' }}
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
    gap: 8px;
    padding: 12px 28px;
    border: none;
    border-radius: 12px;
    font-size: 15px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35);
    position: relative;
    overflow: hidden;
}

.btn-add::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.25), transparent);
    transition: left 0.5s;
}

.btn-add:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 28px rgba(37, 99, 235, 0.5);
}

.btn-add:hover::before {
    left: 100%;
}

.btn-add:active {
    transform: translateY(-3px) scale(0.97);
}

.btn-add-icon {
    font-size: 20px;
    font-weight: 300;
    line-height: 1;
}

/* ======== 批量操作按钮 ======== */
.header-actions {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.btn-batch {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 12px 24px;
    border: 2px solid transparent;
    border-radius: 12px;
    font-size: 14px;
    font-weight: 700;
    color: #fff;
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    white-space: nowrap;
}

.btn-batch:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none !important;
}

.btn-batch-on {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
    box-shadow: 0 6px 20px rgba(16, 185, 129, 0.35);
}

.btn-batch-on:hover:not(:disabled) {
    transform: translateY(-3px);
    box-shadow: 0 10px 28px rgba(16, 185, 129, 0.5);
}

.btn-batch-off {
    background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
    box-shadow: 0 6px 20px rgba(249, 115, 22, 0.35);
}

.btn-batch-off:hover:not(:disabled) {
    transform: translateY(-3px);
    box-shadow: 0 10px 28px rgba(249, 115, 22, 0.5);
}

/* ======== 筛选栏 ======== */
.filter-bar {
    display: flex;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.55) 0%, rgba(248, 250, 252, 0.5) 100%);
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 20px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.5);
    border: 2px solid rgba(37, 99, 235, 0.12);
    backdrop-filter: blur(6px);
}

/* ======== 分组颜色管理器 ======== */
.group-color-manager {
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.55) 0%, rgba(248, 250, 252, 0.5) 100%);
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 20px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.5);
    border: 2px solid rgba(37, 99, 235, 0.12);
    backdrop-filter: blur(6px);
}

.section-title-text {
    font-size: 16px;
    font-weight: 800;
    color: #1e293b;
    margin: 0 0 16px 0;
    letter-spacing: 0.5px;
}

.color-cards-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 12px;
}

.color-card {
    background: #fff;
    border-radius: 12px;
    padding: 14px;
    border: 2px solid #e2e8f0;
    transition: all 0.25s ease;
}

.color-card:hover {
    border-color: #2563eb;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.15);
    transform: translateY(-2px);
}

.color-card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
}

.color-preview {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    border: 2px solid rgba(15, 23, 42, 0.1);
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.1);
}

.group-name {
    font-size: 14px;
    font-weight: 700;
    color: #1e293b;
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.group-name-editable {
    cursor: pointer;
    border-bottom: 1px dashed transparent;
    transition: all 0.2s ease;
    padding: 2px 4px;
    border-radius: 4px;
}

.group-name-editable:hover {
    border-bottom-color: #2563eb;
    background: rgba(37, 99, 235, 0.06);
}

.group-rename-input {
    font-size: 13px;
    font-weight: 700;
    color: #1e293b;
    border: 2px solid #f59e0b;
    border-radius: 6px;
    padding: 4px 8px;
    outline: none;
    background: #fff;
    width: 100%;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
}

.btn-rename-group {
    width: 24px;
    height: 24px;
    padding: 0;
    border: none;
    border-radius: 4px;
    background: transparent;
    color: #94a3b8;
    font-size: 12px;
    cursor: pointer;
    transition: all 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.btn-rename-group:hover {
    background: rgba(37, 99, 235, 0.1);
    color: #2563eb;
}

.btn-delete-group {
    width: 24px;
    height: 24px;
    padding: 0;
    border: none;
    border-radius: 4px;
    background: transparent;
    color: #94a3b8;
    cursor: pointer;
    transition: all 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.btn-delete-group:hover {
    background: rgba(239, 68, 68, 0.12);
    color: #ef4444;
}

.color-card-body {
    display: flex;
    align-items: center;
    gap: 10px;
}

.color-picker-small {
    width: 36px;
    height: 32px;
    border: 2px solid #e2e8f0;
    border-radius: 8px;
    cursor: pointer;
    padding: 2px;
    background: #fff;
    transition: border-color 0.2s ease;
}

.color-picker-small:hover {
    border-color: #2563eb;
}

.color-hex {
    font-size: 13px;
    font-weight: 600;
    color: #475569;
    font-family: monospace;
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

.filter-select {
    padding: 10px 36px 10px 14px;
    border-radius: 10px;
    border: 2px solid #e2e8f0;
    font-size: 14px;
    font-weight: 600;
    outline: none;
    transition: all 0.25s ease;
    background: #f8fafc;
    color: #1e293b;
    cursor: pointer;
    appearance: none;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23475569' d='M6 8L1 3h10z'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 12px center;
}

.filter-select:focus {
    border-color: #2563eb;
    box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
    background-color: #fff;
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

.btn-draft-box {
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

.btn-draft-box:hover {
    border-color: #f59e0b;
    color: #d97706;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(245, 158, 11, 0.15);
}

.btn-draft-box.active {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    color: #fff;
    border-color: transparent;
    box-shadow: 0 4px 14px rgba(245, 158, 11, 0.35);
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
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.55) 0%, rgba(248, 250, 252, 0.5) 100%);
    border-radius: 20px;
    box-shadow: 0 6px 24px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.5);
    border: 2px solid rgba(37, 99, 235, 0.12);
    overflow: hidden;
    backdrop-filter: blur(6px);
}

.pet-table {
    width: 100%;
    border-collapse: collapse;
    table-layout: auto;
}

.pet-table thead {
    background: linear-gradient(135deg, #1e293b 0%, #1e3a5f 50%, #0f2847 100%);
}

.pet-table th {
    padding: 14px 16px;
    font-size: 13px;
    font-weight: 700;
    color: #cbd5e1;
    text-align: left;
    letter-spacing: 0.5px;
    white-space: nowrap;
    border-bottom: 2px solid rgba(59, 130, 246, 0.25);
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

.drag-fallback {
    opacity: 0.95 !important;
    background: #ffffff !important;
    border-radius: 12px !important;
    box-shadow: 0 18px 44px rgba(15, 23, 42, 0.28), 0 0 0 2px rgba(99, 102, 241, 0.35) !important;
    overflow: hidden;
    table-layout: fixed;
    pointer-events: none;
}

.drag-dragging {
    opacity: 0.45;
}

.drag-fallback td {
    background: #ffffff;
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

.price-tag {
    display: inline-block;
    padding: 4px 16px;
    border-radius: 20px;
    font-size: 14px;
    font-weight: 800;
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 10px rgba(245, 158, 11, 0.3);
    transition: all 0.25s ease;
}

.price-tag.editable {
    cursor: pointer;
}

.price-tag.editable:hover {
    transform: scale(1.08);
    box-shadow: 0 4px 16px rgba(245, 158, 11, 0.45);
    background: linear-gradient(135deg, #d97706 0%, #b45309 100%);
}

.price-cell {
    display: flex;
    align-items: center;
    justify-content: center;
}

.price-input {
    width: 70px;
    padding: 6px 12px;
    border-radius: 8px;
    border: 2px solid #f59e0b;
    font-size: 14px;
    font-weight: 700;
    text-align: center;
    background: #fff;
    color: #1e293b;
    outline: none;
    box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.2);
    transition: all 0.2s ease;
}

.price-input:focus {
    border-color: #d97706;
    box-shadow: 0 0 0 4px rgba(245, 158, 11, 0.35);
}

.price-input::-webkit-outer-spin-button,
.price-input::-webkit-inner-spin-button {
    -webkit-appearance: none;
    margin: 0;
}

.price-input[type=number] {
    -moz-appearance: textfield;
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
    background: rgba(245, 158, 11, 0.12);
    color: #d97706;
    border: 1px solid rgba(245, 158, 11, 0.3);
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
.form-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
}

.form-group {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 16px;
}

.form-label {
    font-size: 14px;
    font-weight: 700;
    color: #334155;
}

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

.form-textarea {
    padding: 10px 14px;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
    background: #f8fafc;
    outline: none;
    transition: all 0.2s ease;
    resize: vertical;
    font-family: inherit;
}

.form-textarea:focus {
    border-color: #2563eb;
    box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.1);
    background: #fff;
}

.form-textarea::placeholder {
    color: #cbd5e1;
}

/* 能力特点编辑 */
.add-ability-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 6px;
    border: 2px solid #2563eb;
    background: #fff;
    color: #2563eb;
    font-size: 16px;
    font-weight: 700;
    cursor: pointer;
    margin-left: 8px;
    transition: all 0.2s ease;
}

.add-ability-btn:hover {
    background: #2563eb;
    color: #fff;
    transform: scale(1.1);
}

.abilities-list-edit {
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.ability-item {
    display: flex;
    gap: 10px;
    align-items: center;
}

.ability-input {
    flex: 1;
}

.remove-ability-btn {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    border: 2px solid #ef4444;
    background: #fff;
    color: #ef4444;
    font-size: 20px;
    font-weight: 300;
    cursor: pointer;
    transition: all 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.remove-ability-btn:hover {
    background: #ef4444;
    color: #fff;
    transform: scale(1.1);
}

.no-abilities-hint {
    font-size: 13px;
    color: #94a3b8;
    font-style: italic;
    margin: 0;
    padding: 12px;
    text-align: center;
    background: #f8fafc;
    border-radius: 8px;
    border: 2px dashed #e2e8f0;
}

.custom-group-input {
    margin-top: 4px;
}

/* 颜色选择器 */
.color-picker-section {
    margin-top: 12px;
}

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

.upload-row {
    margin-top: 10px;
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
    gap: 8px;
    padding: 10px 28px;
    border: 2px solid #f59e0b;
    border-radius: 12px;
    font-size: 14px;
    font-weight: 700;
    color: #d97706;
    background: #fffbeb;
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-draft:hover:not(:disabled) {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    color: #fff;
    border-color: transparent;
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(245, 158, 11, 0.4);
}

.btn-draft:active:not(:disabled) {
    transform: translateY(0) scale(0.98);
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

    .filter-select {
        flex: 1;
        min-width: 0;
        width: 100%;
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
    .group-color-manager {
        padding: 14px;
        border-radius: 14px;
        margin-bottom: 14px;
    }

    .color-cards-grid {
        grid-template-columns: 1fr;
        gap: 10px;
    }

    .section-title-text {
        font-size: 15px;
        margin-bottom: 12px;
    }
}

/* ======== 草稿箱模式样式 ======== */
.pet-manage-page.draft-mode .page-header {
    padding-bottom: 16px;
    border-bottom: 2px solid rgba(245, 158, 11, 0.15);
    margin-bottom: 20px;
}

.draft-mode .page-title {
    color: #000000;
    -webkit-text-fill-color: #000000;
}

.page-subtitle {
    font-size: 14px;
    color: #92400e;
    margin: 4px 0 0 0;
    font-weight: 500;
    opacity: 0.7;
}

.btn-draft-add {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%) !important;
    box-shadow: 0 6px 20px rgba(245, 158, 11, 0.35) !important;
}

.btn-draft-add:hover {
    box-shadow: 0 10px 28px rgba(245, 158, 11, 0.5) !important;
}

.draft-count-badge {
    display: inline-flex;
    align-items: center;
    padding: 8px 18px;
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.12) 0%, rgba(217, 119, 6, 0.08) 100%);
    border: 2px solid rgba(245, 158, 11, 0.25);
    border-radius: 12px;
    font-size: 14px;
    font-weight: 700;
    color: #92400e;
    white-space: nowrap;
}

.filter-bar-draft {
    border-color: rgba(245, 158, 11, 0.2) !important;
    background: linear-gradient(145deg, rgba(255, 251, 235, 0.98) 0%, rgba(254, 243, 199, 0.94) 100%) !important;
}

.btn-back-pets {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 10px 18px;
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

.btn-back-pets:hover {
    border-color: #2563eb;
    color: #2563eb;
    transform: translateX(-3px);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
}

.draft-mode .table-wrapper {
    border-color: rgba(245, 158, 11, 0.2) !important;
    background: linear-gradient(145deg, rgba(255, 251, 235, 0.98) 0%, rgba(254, 243, 199, 0.94) 100%) !important;
}

.draft-mode .pet-table thead {
    background: linear-gradient(135deg, #78350f 0%, #92400e 50%, #78350f 100%) !important;
    border-bottom-color: rgba(245, 158, 11, 0.4) !important;
}

.draft-mode .pet-table th {
    color: #fcd34d !important;
}

.draft-mode .pet-table tbody tr:hover {
    background: rgba(245, 158, 11, 0.06) !important;
}

.draft-mode .drag-handle:hover,
.draft-mode .pet-row:hover .drag-handle {
    color: #d97706 !important;
}

.draft-mode .btn-sort.active {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%) !important;
    box-shadow: 0 4px 14px rgba(245, 158, 11, 0.4) !important;
}

.draft-mode .btn-sort:hover {
    border-color: #f59e0b !important;
    color: #d97706 !important;
    box-shadow: 0 4px 12px rgba(245, 158, 11, 0.15) !important;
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

.mobile-price-input {
    width: 64px;
    padding: 4px 8px;
    font-size: 13px;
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

.mobile-btn-draft {
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.mobile-btn-delete {
    color: #fff;
    background: linear-gradient(135deg, #f87171 0%, #ef4444 100%);
    box-shadow: 0 2px 8px rgba(248, 113, 113, 0.3);
}

.mobile-btn-complete {
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.mobile-btn-finish {
    color: #fff;
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

/* 草稿箱模式下移动端卡片样式 */
.draft-mode .mobile-pet-card {
    border-color: rgba(245, 158, 11, 0.2);
    background: linear-gradient(145deg, rgba(255, 251, 235, 0.98) 0%, rgba(254, 243, 199, 0.94) 100%);
}

.draft-mode .mobile-empty {
    border-color: rgba(245, 158, 11, 0.2);
    background: linear-gradient(145deg, rgba(255, 251, 235, 0.98) 0%, rgba(254, 243, 199, 0.94) 100%);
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

    .search-input,
    .filter-select {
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

    .group-color-manager {
        padding: 12px;
    }

    .color-card {
        padding: 12px;
    }

    .group-name {
        font-size: 13px;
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
</style>