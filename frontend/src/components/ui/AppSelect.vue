<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'

export interface SelectOption {
    value: string
    label: string
    icon?: string
    color?: string
    desc?: string
}

interface Props {
    modelValue: string | null | undefined
    options: SelectOption[]
    placeholder?: string
    clearable?: boolean
    size?: 'sm' | 'md'
    disabled?: boolean
    align?: 'left' | 'right'
    /** 空值选项文案（用于“全部”等场景） */
    emptyLabel?: string
}

const props = withDefaults(defineProps<Props>(), {
    placeholder: '请选择',
    clearable: false,
    size: 'md',
    disabled: false,
    align: 'left',
    emptyLabel: ''
})

const emit = defineEmits<{
    'update:modelValue': [value: string | null]
}>()

const open = ref(false)
const triggerRef = ref<HTMLElement | null>(null)
const menuStyle = ref<Record<string, string>>({})

const current = computed(() => {
    const v = props.modelValue ?? ''
    if (v === '' || v === null) {
        return props.emptyLabel ? { value: '', label: props.emptyLabel } : null
    }
    return props.options.find(o => o.value === v) || { value: v, label: v }
})

const menuWidth = computed(() => Math.max(triggerRef.value?.offsetWidth || 0, 168))

function measure() {
    const el = triggerRef.value
    if (!el) return
    const rect = el.getBoundingClientRect()
    const menuHeight = Math.min(props.options.length * 34 + 12, 280)
    const openUp = rect.bottom + menuHeight + 10 > window.innerHeight && rect.top - menuHeight - 10 > 0
    const left = props.align === 'right'
        ? Math.max(8, rect.right - menuWidth.value)
        : Math.min(rect.left, window.innerWidth - menuWidth.value - 8)
    menuStyle.value = {
        left: `${left}px`,
        [openUp ? 'bottom' : 'top']: openUp
            ? `${window.innerHeight - rect.top + 6}px`
            : `${rect.bottom + 6}px`,
        width: `${menuWidth.value}px`
    }
}

async function toggle() {
    if (props.disabled) return
    open.value = !open.value
    if (open.value) {
        await nextTick()
        measure()
    }
}

function select(option: SelectOption) {
    emit('update:modelValue', option.value)
    open.value = false
}

function clearValue(e: Event) {
    e.stopPropagation()
    emit('update:modelValue', null)
}

function handleDocClick(e: MouseEvent) {
    if (!open.value) return
    const target = e.target as HTMLElement
    if (triggerRef.value?.contains(target)) return
    if (target.closest('.app-select-menu')) return
    open.value = false
}

function closeOnScroll() {
    if (open.value) open.value = false
}

watch(open, val => {
    if (val) {
        window.addEventListener('scroll', closeOnScroll, true)
        window.addEventListener('resize', closeOnScroll)
    } else {
        window.removeEventListener('scroll', closeOnScroll, true)
        window.removeEventListener('resize', closeOnScroll)
    }
})

document.addEventListener('click', handleDocClick)
onBeforeUnmount(() => {
    document.removeEventListener('click', handleDocClick)
    window.removeEventListener('scroll', closeOnScroll, true)
    window.removeEventListener('resize', closeOnScroll)
})
</script>

<template>
    <div class="app-select" :class="[`size-${size}`, { open, disabled }]">
        <button
            ref="triggerRef"
            type="button"
            class="app-select-trigger"
            :disabled="disabled"
            @click="toggle"
        >
            <span v-if="current?.color" class="opt-dot" :style="{ background: current.color }" />
            <img v-else-if="current?.icon" class="opt-icon" :src="current.icon" :alt="current.label" />
            <span class="trigger-text" :class="{ placeholder: !current }">
                {{ current ? current.label : placeholder }}
            </span>
            <span
                v-if="clearable && current && current.value !== ''"
                class="clear-btn"
                @click="clearValue"
            >
                <AppIcon name="x" :size="12" />
            </span>
            <AppIcon name="chevron-down" :size="14" class="chevron" />
        </button>

        <Teleport to="body">
            <transition name="select-pop">
                <div v-if="open" class="app-select-menu" :class="`size-${size}`" :style="menuStyle">
                    <button
                        v-for="opt in options"
                        :key="opt.value"
                        type="button"
                        class="app-select-option"
                        :class="{ selected: (modelValue ?? '') === opt.value }"
                        @click="select(opt)"
                    >
                        <span v-if="opt.color" class="opt-dot" :style="{ background: opt.color }" />
                        <img v-else-if="opt.icon" class="opt-icon" :src="opt.icon" :alt="opt.label" />
                        <span class="opt-label">{{ opt.label }}</span>
                        <span v-if="opt.desc" class="opt-desc">{{ opt.desc }}</span>
                        <AppIcon
                            v-if="(modelValue ?? '') === opt.value"
                            name="check"
                            :size="14"
                            class="opt-check"
                        />
                    </button>
                    <div v-if="!options.length" class="app-select-empty">暂无可选项</div>
                </div>
            </transition>
        </Teleport>
    </div>
</template>

<style scoped>
.app-select {
    position: relative;
    display: inline-block;
    width: 100%;
}

.app-select-trigger {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 0 10px;
    height: 36px;
    border-radius: 10px;
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: rgba(248, 250, 252, 0.9);
    color: #334155;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    outline: none;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
}

.size-sm .app-select-trigger {
    height: 30px;
    padding: 0 9px;
    font-size: 12.5px;
    border-radius: 9px;
}

.app-select-trigger:hover {
    border-color: rgba(59, 130, 246, 0.5);
    background: #ffffff;
}

.app-select.open .app-select-trigger {
    border-color: #3b82f6;
    background: #ffffff;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.app-select.disabled .app-select-trigger {
    opacity: 0.55;
    cursor: not-allowed;
}

.trigger-text {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    text-align: left;
}

.trigger-text.placeholder {
    color: #a4b1c2;
    font-weight: 500;
}

.chevron {
    color: #94a3b8;
    flex-shrink: 0;
    transition: transform 0.2s ease;
}

.app-select.open .chevron {
    transform: rotate(180deg);
}

.clear-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: rgba(148, 163, 184, 0.24);
    color: #64748b;
    flex-shrink: 0;
}

.clear-btn:hover {
    background: rgba(239, 68, 68, 0.18);
    color: #ef4444;
}

.opt-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
    box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.9);
}

.opt-icon {
    width: 16px;
    height: 16px;
    object-fit: contain;
    flex-shrink: 0;
}
</style>

<style>
/* 菜单被 Teleport 到 body，因此不受 scoped 限制 */
.app-select-menu {
    position: fixed;
    z-index: 3000;
    padding: 5px;
    border-radius: 12px;
    background: #ffffff;
    border: 1px solid rgba(148, 163, 184, 0.22);
    box-shadow: 0 18px 40px -12px rgba(15, 23, 42, 0.28);
    max-height: 280px;
    overflow-y: auto;
    overscroll-behavior: contain;
}

.app-select-menu::-webkit-scrollbar {
    width: 6px;
}

.app-select-menu::-webkit-scrollbar-thumb {
    background: rgba(148, 163, 184, 0.45);
    border-radius: 3px;
}

.app-select-option {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 7px;
    height: 32px;
    padding: 0 9px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: #475569;
    font-size: 13px;
    font-weight: 600;
    text-align: left;
    cursor: pointer;
    transition: background 0.14s ease, color 0.14s ease;
}

.app-select-menu.size-sm .app-select-option {
    height: 30px;
    font-size: 12.5px;
}

.app-select-option:hover {
    background: #f1f5fb;
    color: #2563eb;
}

.app-select-option.selected {
    background: rgba(59, 130, 246, 0.1);
    color: #2563eb;
}

.opt-label {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.opt-desc {
    font-size: 11px;
    font-weight: 500;
    color: #a4b1c2;
}

.opt-check {
    color: #2563eb;
    flex-shrink: 0;
}

.app-select-empty {
    padding: 10px 9px;
    font-size: 12px;
    color: #a4b1c2;
    text-align: center;
}

.select-pop-enter-active,
.select-pop-leave-active {
    transition: opacity 0.15s ease, transform 0.15s ease;
    transform-origin: top center;
}

.select-pop-enter-from,
.select-pop-leave-to {
    opacity: 0;
    transform: translateY(-4px) scale(0.97);
}
</style>
