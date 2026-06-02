<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { getPets, getGroups, getSiteConfig, getCachedSiteConfig } from '@/api'
import type { Pet, FilterOptions } from '@/types'
import { initGroupColors } from '@/utils/constants/groupColors'
import PetCard from '@/components/ui/PetCard.vue'
import PetModal from '@/components/ui/PetModal.vue'
import MessageModal from '@/components/ui/MessageModal.vue'
import FilterBar from '@/components/ui/FilterBar.vue'
import AnnouncementBar from '@/components/ui/AnnouncementBar.vue'
import HeaderParticles from '@/components/ui/HeaderParticles.vue'

const router = useRouter()

const pets = ref<Pet[]>([])
const groups = ref<string[]>([])
const loading = ref(true)
const error = ref('')
const selectedPet = ref<Pet | null>(null)
const showModal = ref(false)
const showMessageModal = ref(false)
const canvasBgRef = ref<HTMLCanvasElement | null>(null)
const canvasSnowRef = ref<HTMLCanvasElement | null>(null)
const titleIconSrc = '/images/balls/棱镜球.png'
const prismBallRef = ref<HTMLElement | null>(null)
const cachedConfig = getCachedSiteConfig()
const siteConfig = ref<Record<string, string>>(cachedConfig || { qq_group: '', phone: '', qq: '', game_id: '' })
const headerBgUrl = ref(cachedConfig?.['bg_home'] || '')

async function loadSiteConfig() {
    try {
        const config = await getSiteConfig()
        siteConfig.value = config
        headerBgUrl.value = config['bg_home'] || '/images/bg/高举迪莫.jpg'
    } catch (err) {
        console.error('加载站点配置失败:', err)
        if (!headerBgUrl.value) {
            headerBgUrl.value = '/images/bg/高举迪莫.jpg'
        }
    }
}

const headerBgWrapperStyle = computed(() => {
    const scale = parseFloat(siteConfig.value['bg_home_scale'] || '100') / 100
    const posX = parseFloat(siteConfig.value['bg_home_pos_x'] || '50')
    const posY = parseFloat(siteConfig.value['bg_home_pos_y'] || '50')
    return {
        width: `${scale * 100}%`,
        height: `${scale * 100}%`,
        left: `${50 - posX * scale}%`,
        top: `${50 - posY * scale}%`
    }
})

// ──── 棱镜球 Animatable 交互（参照 animejs createAnimatable + Draggable） ────
const prismState = reactive({
    following: false,
    originX: 0,
    originY: 0,
    currentX: 0,
    currentY: 0,
    targetX: 0,
    targetY: 0,
    velocityX: 0,
    velocityY: 0,
    rafId: 0,
    rotation: 0,
    scale: 1,
    trailDots: [] as { x: number; y: number; age: number; hue: number }[],
    bounceScale: 1,
    bounceDecay: 0
})

const PRISM_SIZE = 72
const ROTATION_SPEED = 360 / 60 // 360°/s at 60fps = 6°/frame
const FOLLOW_EASE = 0.08
const BOUNCE_RESTITUTION = 0.6
let prismOriginalParent: HTMLElement | null = null
let prismPlaceholder: HTMLElement | null = null

function onPrismBallClick(e: MouseEvent) {
    e.stopPropagation()
    if (prismState.following) {
        prismReturnHome()
    } else {
        prismStartFollow()
    }
}

function prismStartFollow() {
    const el = prismBallRef.value
    if (!el) return

    const rect = el.getBoundingClientRect()
    prismState.originX = rect.left + rect.width / 2
    prismState.originY = rect.top + rect.height / 2
    prismState.currentX = prismState.originX
    prismState.currentY = prismState.originY
    prismState.targetX = prismState.originX
    prismState.targetY = prismState.originY
    prismState.velocityX = 0
    prismState.velocityY = 0
    prismState.following = true
    prismState.scale = 1.15
    prismState.rotation = 0
    prismState.trailDots = []
    prismState.bounceScale = 1
    prismState.bounceDecay = 0

    // 用占位元素保持 header 布局不变
    prismPlaceholder = document.createElement('div')
    prismPlaceholder.id = 'prism-placeholder'
    prismPlaceholder.style.cssText = `width:${PRISM_SIZE}px;height:${PRISM_SIZE}px;margin-bottom:8px;visibility:hidden;`
    el.parentNode!.insertBefore(prismPlaceholder, el)

    // 把球从 header 移到 body，突破 overflow:hidden 裁剪
    prismOriginalParent = el.parentNode as HTMLElement
    document.body.appendChild(el)

    el.style.animation = 'none'
    el.style.position = 'fixed'
    el.style.zIndex = '999999'
    el.style.pointerEvents = 'auto'
    el.style.margin = '0'
    el.style.left = (prismState.originX - PRISM_SIZE / 2) + 'px'
    el.style.top = (prismState.originY - PRISM_SIZE / 2) + 'px'
    el.style.filter = 'none'

    window.addEventListener('mousemove', prismOnMouseMove)
    document.addEventListener('mousedown', prismOnDocClick)
    prismAnimate()
}

function prismOnMouseMove(e: MouseEvent) {
    prismState.targetX = e.clientX
    prismState.targetY = e.clientY
}

function prismOnDocClick(e: MouseEvent) {
    const el = prismBallRef.value
    if (!el || !prismState.following) return
    if (el.contains(e.target as Node)) return
    prismReturnHome()
}

function prismAnimate() {
    if (!prismState.following) return

    const prevX = prismState.currentX
    const prevY = prismState.currentY

    const dx = prismState.targetX - prismState.currentX
    const dy = prismState.targetY - prismState.currentY
    prismState.velocityX = dx * FOLLOW_EASE
    prismState.velocityY = dy * FOLLOW_EASE
    prismState.currentX += prismState.velocityX
    prismState.currentY += prismState.velocityY

    // 边界碰撞检测
    const halfSize = PRISM_SIZE / 2
    const winW = window.innerWidth
    const winH = window.innerHeight
    let bounced = false

    if (prismState.currentX - halfSize < 0) {
        prismState.currentX = halfSize
        prismState.velocityX = Math.abs(prismState.velocityX) * BOUNCE_RESTITUTION
        prismState.targetX = halfSize + 20
        bounced = true
    } else if (prismState.currentX + halfSize > winW) {
        prismState.currentX = winW - halfSize
        prismState.velocityX = -Math.abs(prismState.velocityX) * BOUNCE_RESTITUTION
        prismState.targetX = winW - halfSize - 20
        bounced = true
    }

    if (prismState.currentY - halfSize < 0) {
        prismState.currentY = halfSize
        prismState.velocityY = Math.abs(prismState.velocityY) * BOUNCE_RESTITUTION
        prismState.targetY = halfSize + 20
        bounced = true
    } else if (prismState.currentY + halfSize > winH) {
        prismState.currentY = winH - halfSize
        prismState.velocityY = -Math.abs(prismState.velocityY) * BOUNCE_RESTITUTION
        prismState.targetY = winH - halfSize - 20
        bounced = true
    }

    if (bounced) {
        prismState.bounceScale = 0.8
        prismState.bounceDecay = 10
    }

    // 碰撞弹性恢复
    if (prismState.bounceDecay > 0) {
        prismState.bounceDecay--
        prismState.bounceScale += (1 - prismState.bounceScale) * 0.2
    } else {
        prismState.bounceScale += (1 - prismState.bounceScale) * 0.1
    }

    // 持续旋转：360°/s
    prismState.rotation = (prismState.rotation + ROTATION_SPEED) % 360

    const el = prismBallRef.value
    if (el) {
        el.style.left = (prismState.currentX - PRISM_SIZE / 2) + 'px'
        el.style.top = (prismState.currentY - PRISM_SIZE / 2) + 'px'
        el.style.transform = `scale(${prismState.scale * prismState.bounceScale}) rotate(${prismState.rotation}deg)`
        el.style.filter = 'none'
    }

    // 拖尾粒子
    const moveDx = prismState.currentX - prevX
    const moveDy = prismState.currentY - prevY
    if (Math.abs(moveDx) > 1 || Math.abs(moveDy) > 1) {
        prismState.trailDots.push({
            x: prismState.currentX,
            y: prismState.currentY,
            age: 0,
            hue: (prismState.rotation / 360 * 360) % 360
        })
    }
    if (prismState.trailDots.length > 45) {
        prismState.trailDots.shift()
    }
    prismRenderTrail()

    prismState.rafId = requestAnimationFrame(prismAnimate)
}

function prismRenderTrail() {
    document.querySelectorAll('.prism-trail').forEach(el => el.remove())

    prismState.trailDots.forEach((dot) => {
        dot.age++
        const opacity = Math.max(0, 1 - dot.age / 35)
        const size = Math.max(3, 14 - dot.age * 0.28)
        if (opacity <= 0) return

        const d = document.createElement('div')
        d.className = 'prism-trail'
        d.style.cssText = `
            position:fixed;z-index:999998;pointer-events:none;
            width:${size}px;height:${size}px;border-radius:50%;
            background:hsla(${dot.hue},90%,65%,${opacity});
            box-shadow:0 0 ${size * 2}px hsla(${dot.hue},80%,55%,${opacity * 0.7});
            left:${dot.x - size / 2}px;top:${dot.y - size / 2}px;
        `
        document.body.appendChild(d)
    })

    prismState.trailDots = prismState.trailDots.filter(d => d.age < 35)
}

function prismReturnHome() {
    prismState.following = false
    window.removeEventListener('mousemove', prismOnMouseMove)
    document.removeEventListener('mousedown', prismOnDocClick)
    cancelAnimationFrame(prismState.rafId)

    document.querySelectorAll('.prism-trail').forEach(el => el.remove())
    prismState.trailDots = []

    const el = prismBallRef.value
    if (!el) return

    prismState.targetX = prismState.originX
    prismState.targetY = prismState.originY

    let frame = 0
    const totalFrames = 50

    function springBack() {
        if (!el) return
        frame++
        const progress = frame / totalFrames
        const ease = 0.1
        const dx = prismState.targetX - prismState.currentX
        const dy = prismState.targetY - prismState.currentY
        prismState.currentX += dx * ease
        prismState.currentY += dy * ease

        // 持续旋转（减速）
        prismState.rotation = (prismState.rotation + ROTATION_SPEED * (1 - progress * 0.7)) % 360

        const scaleVal = prismState.scale * (1 + Math.sin(progress * Math.PI) * 0.1)
        el.style.left = (prismState.currentX - PRISM_SIZE / 2) + 'px'
        el.style.top = (prismState.currentY - PRISM_SIZE / 2) + 'px'
        el.style.transform = `scale(${scaleVal}) rotate(${prismState.rotation}deg)`
        el.style.filter = 'none'

        if (frame < totalFrames && (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5)) {
            requestAnimationFrame(springBack)
        } else {
            el.style.position = ''
            el.style.zIndex = ''
            el.style.left = ''
            el.style.top = ''
            el.style.margin = ''
            el.style.transform = ''
            el.style.filter = ''
            el.style.transition = ''
            el.style.animation = ''

            // 把球从 body 移回 header 原位，再删除占位元素
            const placeholder = document.getElementById('prism-placeholder')
            if (prismOriginalParent && placeholder) {
                prismOriginalParent.insertBefore(el, placeholder)
                prismOriginalParent = null
            } else if (prismOriginalParent) {
                prismOriginalParent.appendChild(el)
                prismOriginalParent = null
            }
            if (placeholder) placeholder.remove()
            prismPlaceholder = null
        }
    }

    springBack()
}

/* ======== 背景粒子连线网络 ======== */
interface NetParticle {
  x: number; y: number; vx: number; vy: number; r: number
}

let bgAnimId = 0
let bgCtx: CanvasRenderingContext2D | null = null
let bgW = 0; let bgH = 0
let bgDpr = 1
let netParticles: NetParticle[] = []
let mouseX = -999; let mouseY = -999

function initBgCanvas() {
  const canvas = canvasBgRef.value
  if (!canvas) return
  bgCtx = canvas.getContext('2d')
  bgDpr = window.devicePixelRatio || 1
  bgW = window.innerWidth
  bgH = window.innerHeight
  canvas.width = bgW * bgDpr
  canvas.height = bgH * bgDpr
  canvas.style.width = bgW + 'px'
  canvas.style.height = bgH + 'px'
  const count = Math.floor((bgW * bgH) / 15000)
  netParticles = Array.from({ length: count }, () => ({
    x: Math.random() * bgW,
    y: Math.random() * bgH,
    vx: (Math.random() - 0.5) * 0.5,
    vy: (Math.random() - 0.5) * 0.5,
    r: Math.random() * 2.2 + 1
  }))
  window.addEventListener('mousemove', onMouseMove)
  window.addEventListener('resize', resizeBg)
  animateBg()
}

function resizeBg() {
  const canvas = canvasBgRef.value
  if (!canvas) return
  bgDpr = window.devicePixelRatio || 1
  bgW = window.innerWidth
  bgH = window.innerHeight
  canvas.width = bgW * bgDpr
  canvas.height = bgH * bgDpr
  canvas.style.width = bgW + 'px'
  canvas.style.height = bgH + 'px'
}

function onMouseMove(e: MouseEvent) {
  mouseX = e.clientX
  mouseY = e.clientY
}

function animateBg() {
  if (!bgCtx) return
  const ctx = bgCtx
  ctx.setTransform(bgDpr, 0, 0, bgDpr, 0, 0)
  ctx.clearRect(0, 0, bgW, bgH)

  for (const p of netParticles) {
    p.x += p.vx
    p.y += p.vy
    if (p.x < 0 || p.x > bgW) p.vx *= -1
    if (p.y < 0 || p.y > bgH) p.vy *= -1

    ctx.beginPath()
    ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
    ctx.fillStyle = 'rgba(147, 197, 253, 0.6)'
    ctx.fill()
  }

  for (let i = 0; i < netParticles.length; i++) {
    for (let j = i + 1; j < netParticles.length; j++) {
      const dx = netParticles[i].x - netParticles[j].x
      const dy = netParticles[i].y - netParticles[j].y
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist < 120) {
        ctx.beginPath()
        ctx.moveTo(netParticles[i].x, netParticles[i].y)
        ctx.lineTo(netParticles[j].x, netParticles[j].y)
        ctx.strokeStyle = `rgba(147, 197, 253, ${0.22 * (1 - dist / 120)})`
        ctx.lineWidth = 0.6
        ctx.stroke()
      }
    }

    const mdx = netParticles[i].x - mouseX
    const mdy = netParticles[i].y - mouseY
    const mDist = Math.sqrt(mdx * mdx + mdy * mdy)
    if (mDist < 180) {
      ctx.beginPath()
      ctx.moveTo(netParticles[i].x, netParticles[i].y)
      ctx.lineTo(mouseX, mouseY)
      ctx.strokeStyle = `rgba(96, 165, 250, ${0.35 * (1 - mDist / 180)})`
      ctx.lineWidth = 0.8
      ctx.stroke()
    }
  }

  bgAnimId = requestAnimationFrame(animateBg)
}

function destroyBg() {
  if (bgAnimId) { cancelAnimationFrame(bgAnimId); bgAnimId = 0 }
  window.removeEventListener('mousemove', onMouseMove)
  window.removeEventListener('resize', resizeBg)
  netParticles = []; bgCtx = null
}

/* ======== Header 多元素粒子雪花特效 ======== */
interface HeaderSnow {
  x: number; y: number; size: number; speed: number; wind: number
  opacity: number; swing: number; swingT: number; rotation: number; rotSpeed: number
  imgIndex: number
}

let snowAnimId = 0
let snowCtx: CanvasRenderingContext2D | null = null
let snowW = 0; let snowH = 0
let snowDpr = 1
let headerSnows: HeaderSnow[] = []
const snowImgs: (HTMLImageElement | null)[] = [null, null, null]
const snowImgPaths = [
  '/images/balls/织梦棱镜球.png',
  '/images/balls/可可果球.png',
  '/images/balls/国王球.png'
]
let snowImgsLoaded = 0
let headerEl: HTMLElement | null = null

function initHeaderSnow() {
  const canvas = canvasSnowRef.value
  if (!canvas) return
  snowCtx = canvas.getContext('2d')
  headerEl = canvas.closest('.app-header') as HTMLElement
  snowImgsLoaded = 0
  snowImgs.fill(null)
  snowImgPaths.forEach((path, i) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      snowImgs[i] = img
      snowImgsLoaded++
      if (snowImgsLoaded >= snowImgPaths.length) startHeaderSnow()
    }
    img.onerror = () => {
      console.warn(`雪花素材加载失败: ${path}`)
      snowImgsLoaded++
      if (snowImgsLoaded >= snowImgPaths.length) startHeaderSnow()
    }
    img.src = path
  })
  window.addEventListener('resize', resizeHeaderSnow)
}

function startHeaderSnow() {
  resizeHeaderSnow()
  createHeaderSnows()
  animateHeaderSnow()
}

function resizeHeaderSnow() {
  const canvas = canvasSnowRef.value
  if (!canvas || !headerEl) return
  snowDpr = window.devicePixelRatio || 1
  snowW = headerEl.offsetWidth
  snowH = headerEl.offsetHeight
  canvas.width = snowW * snowDpr
  canvas.height = snowH * snowDpr
  canvas.style.width = snowW + 'px'
  canvas.style.height = snowH + 'px'
}

function createHeaderSnows() {
  headerSnows = []
  const count = 28
  for (let i = 0; i < count; i++) {
    headerSnows.push({
      x: Math.random() * (snowW || window.innerWidth),
      y: Math.random() * (snowH || 360),
      size: Math.random() * 18 + 12,
      speed: Math.random() * 0.7 + 0.2,
      wind: Math.random() * 0.5 - 0.25,
      opacity: Math.random() * 0.45 + 0.5,
      swing: Math.random() * 0.5 - 0.25,
      swingT: Math.random() * Math.PI * 2,
      rotation: Math.random() * 360,
      rotSpeed: (Math.random() - 0.5) * 1.0,
      imgIndex: Math.floor(Math.random() * 3)
    })
  }
}

function animateHeaderSnow() {
  if (!snowCtx) return
  const ctx = snowCtx
  ctx.setTransform(snowDpr, 0, 0, snowDpr, 0, 0)
  ctx.clearRect(0, 0, snowW, snowH)

  for (const s of headerSnows) {
    s.y += s.speed
    s.swingT += 0.01
    s.x += s.wind + Math.sin(s.swingT) * s.swing
    s.rotation += s.rotSpeed

    if (s.y > snowH + 30) { s.y = -30; s.x = Math.random() * snowW }
    if (s.x > snowW + 30) s.x = -30
    if (s.x < -30) s.x = snowW + 30

    ctx.save()
    ctx.globalAlpha = s.opacity
    ctx.translate(s.x, s.y)
    ctx.rotate((s.rotation * Math.PI) / 180)

    const img = snowImgs[s.imgIndex]
    if (img && img.complete && img.naturalWidth > 0) {
      const srcSize = Math.min(img.naturalWidth, img.naturalHeight)
      const sx = (img.naturalWidth - srcSize) / 2
      const sy = (img.naturalHeight - srcSize) / 2
      ctx.drawImage(img, sx, sy, srcSize, srcSize, -s.size / 2, -s.size / 2, s.size, s.size)
    } else {
      ctx.beginPath()
      const grad = ctx.createRadialGradient(0, 0, 0, 0, 0, s.size * 0.6)
      grad.addColorStop(0, 'rgba(147,197,253,0.95)')
      grad.addColorStop(0.3, 'rgba(96,165,250,0.7)')
      grad.addColorStop(0.6, 'rgba(59,130,246,0.3)')
      grad.addColorStop(1, 'rgba(37,99,235,0)')
      ctx.fillStyle = grad
      ctx.beginPath()
      ctx.arc(0, 0, s.size * 0.45, 0, Math.PI * 2)
      ctx.fill()
      const innerGrad = ctx.createRadialGradient(0, -s.size * 0.15, 0, 0, 0, s.size * 0.25)
      innerGrad.addColorStop(0, 'rgba(255,255,255,0.9)')
      innerGrad.addColorStop(1, 'rgba(191,219,254,0.5)')
      ctx.fillStyle = innerGrad
      ctx.beginPath()
      ctx.arc(0, -s.size * 0.1, s.size * 0.2, 0, Math.PI * 2)
      ctx.fill()
    }

    ctx.restore()
  }

  snowAnimId = requestAnimationFrame(animateHeaderSnow)
}

function destroyHeaderSnow() {
  if (snowAnimId) { cancelAnimationFrame(snowAnimId); snowAnimId = 0 }
  window.removeEventListener('resize', resizeHeaderSnow)
  headerSnows = []; snowCtx = null; snowImgs[0] = null; snowImgs[1] = null; snowImgs[2] = null; headerEl = null
}

const filterOptions = reactive<FilterOptions>({
  group: null,
  search: '',
  sortBy: 'sort_order',
  sortOrder: 'asc',
  attribute: null
})

const titleText = '笑笑&屁屁-洛克王国世界'
const titleChars = ref<{ char: string; delay: number }[]>([])

function initializeTitleChars() {
  titleChars.value = titleText.split('').map((char, index) => ({
    char: char === ' ' ? '\u00A0' : char,
    delay: index * 0.08
  }))
}

const filteredPets = computed(() => {
  let result = [...pets.value]
  
  if (filterOptions.group) {
    result = result.filter(pet => pet.group === filterOptions.group)
  }
  
  if (filterOptions.search) {
    const searchTerm = filterOptions.search.toLowerCase()
    result = result.filter(pet => 
      pet.name.toLowerCase().includes(searchTerm)
    )
  }
  
  if (filterOptions.attribute) {
    result = result.filter(pet => 
      pet.attributes && filterOptions.attribute && pet.attributes.includes(filterOptions.attribute)
    )
  }
  
  if (filterOptions.sortBy === 'price') {
    result.sort((a, b) => {
      if (filterOptions.sortOrder === 'asc') {
        return a.price - b.price
      } else {
        return b.price - a.price
      }
    })
  } else if (filterOptions.sortBy === 'sort_order') {
    result.sort((a, b) => {
      if (filterOptions.sortOrder === 'asc') {
        return a.sort_order - b.sort_order
      } else {
        return b.sort_order - a.sort_order
      }
    })
  }
  
  return result
})

async function loadPets() {
  loading.value = true
  error.value = ''
  try {
    const data = await getPets(
      filterOptions.group || undefined,
      filterOptions.search || undefined,
      filterOptions.sortBy,
      filterOptions.sortOrder,
      filterOptions.attribute || undefined,
      false
    )
    pets.value = data
  } catch (err) {
    error.value = '加载精灵数据失败，请检查后端服务是否启动'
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

function handlePetClick(pet: Pet) {
  selectedPet.value = pet
  showModal.value = true
}

function closeModal() {
  showModal.value = false
}

function goToAdmin() {
  router.push('/admin')
}

watch(filterOptions, () => {
  loadPets()
}, { deep: true })

onMounted(async () => {
  initializeTitleChars()
  initBgCanvas()
  initHeaderSnow()
  await initGroupColors()
  loadGroups()
  loadPets()
  loadSiteConfig()
})

onUnmounted(() => {
  destroyBg()
  destroyHeaderSnow()
})
</script>

<template>
  <div class="app-container">
    <!-- Canvas 粒子连线网络背景 -->
    <canvas ref="canvasBgRef" class="particle-canvas-bg"></canvas>
    
    <!-- 顶部标题 -->
    <header class="app-header">
      <div v-if="headerBgUrl" class="header-bg-wrapper" :style="headerBgWrapperStyle">
        <img :src="headerBgUrl" class="header-bg-img" alt="Header 背景" />
      </div>
      <!-- Header 粒子效果 -->
      <HeaderParticles />
      <div class="header-content">
        <img ref="prismBallRef" class="title-icon" :src="titleIconSrc" alt="棱镜球" @click="onPrismBallClick" />
        <h1 class="header-title">
          <span 
            v-for="(item, index) in titleChars" 
            :key="index" 
            class="title-char"
            :data-char="item.char"
            :style="{ animationDelay: item.delay + 's' }"
          >
            {{ item.char }}
          </span>
        </h1>
        <p class="header-subtitle">精灵图鉴</p>
      </div>
      <div class="header-glow"></div>
    </header>

    <!-- 主要内容 -->
    <main class="main-content">
      <!-- 公告栏 - 移到筛选栏上方 -->
      <AnnouncementBar />

      <!-- 筛选栏 -->
      <div class="filter-wrapper">
        <FilterBar
          :groups="groups"
          :filter-options="filterOptions"
          @update:filter-options="(options) => Object.assign(filterOptions, options)"
        />
      </div>

      <!-- 加载状态 -->
      <div v-if="loading" class="loading-container fade-in">
        <div class="loading-spinner"></div>
        <p class="loading-text">正在召唤精灵...</p>
      </div>

      <!-- 错误状态 -->
      <div v-else-if="error" class="error-container fade-in">
        <p class="error-text">{{ error }}</p>
        <button @click="loadPets" class="retry-button">重新召唤</button>
      </div>

      <!-- 无数据状态 -->
      <div v-else-if="filteredPets.length === 0" class="empty-container fade-in">
        <p class="empty-text">精灵们藏起来了...</p>
        <p class="empty-hint">试试其他召唤方式吧</p>
      </div>

      <!-- 精灵卡片网格 -->
      <transition-group name="pets-list" tag="div" v-else class="pets-grid">
        <PetCard
          v-for="(pet, index) in filteredPets"
          :key="pet.id"
          :pet="pet"
          :index="index"
          @click="handlePetClick(pet)"
          class="pet-card-item"
        />
      </transition-group>

      <!-- 浮动按钮组 -->
    </main>

    <!-- 浮动按钮组（放在根层级，避免被footer遮挡） -->
    <div v-show="!showMessageModal" class="float-btn-group">
      <button class="float-msg-btn" @click="showMessageModal = true" title="留言板">
        <span class="float-msg-icon">💬</span>
      </button>
      <button class="admin-entry" @click="goToAdmin" title="管理后台">
        <span class="admin-entry-icon">⚙️</span>
      </button>
    </div>

    <!-- 页脚 -->
    <footer class="app-footer">
      <p class="footer-text">洛克王国异色精灵展示平台</p>
    </footer>

    <!-- 详情弹窗 -->
    <PetModal
      :pet="selectedPet"
      :pets="filteredPets"
      :visible="showModal"
      @close="closeModal"
    />

    <!-- 留言弹窗 -->
    <MessageModal
      :visible="showMessageModal"
      @close="showMessageModal = false"
    />
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Noto Sans SC', 'Ma Shan Zheng', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  background: linear-gradient(180deg, #0a0f25 0%, #1e293b 50%, #0f172a 100%);
  min-height: 100vh;
  overflow-x: hidden;
}

.app-container {
  min-height: 100vh;
  background: linear-gradient(180deg, #0a0f25 0%, #1e293b 50%, #0f172a 100%);
  position: relative;
}

/* Canvas 粒子连线网络背景 */
.particle-canvas-bg {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}

/* Header 雪花画布 */
.snow-canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}

/* Header 样式 */
.app-header {
  padding: 60px 24px 70px 24px;
  text-align: center;
  box-shadow:
    0 20px 60px rgba(15, 23, 42, 0.6),
    0 -10px 40px rgba(96, 165, 250, 0.08) inset;
  position: relative;
  overflow: hidden;
  border-bottom: 2px solid rgba(255, 255, 255, 0.3);
}

.header-bg-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  overflow: hidden;
  z-index: 0;
}

.header-bg-img {
    width: 100%;
    height: 100%;
    object-fit: contain;
}

.app-header::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 1;
}

.header-glow {
  display: none;
}

.header-content {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.title-icon {
  width: 72px;
  height: 72px;
  object-fit: contain;
  margin-bottom: 8px;
  z-index: 10;
  cursor: pointer;
  will-change: transform, left, top;
}

.title-icon:hover {
  animation: iconFloat 3s ease-in-out infinite;
  filter: drop-shadow(0 0 20px rgba(96, 165, 250, 0.6));
}

@keyframes iconFloat {
  0%, 100% { 
    transform: translateY(0) scale(1) rotate(0deg); 
  }
  25% { 
    transform: translateY(-12px) scale(1.08) rotate(-6deg); 
  }
  50% { 
    transform: translateY(-6px) scale(1.04) rotate(0deg); 
  }
  75% { 
    transform: translateY(-12px) scale(1.08) rotate(6deg); 
  }
}

.header-title {
  font-size: 52px;
  font-weight: 700;
  letter-spacing: 8px;
  position: relative;
  line-height: 1.2;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-wrap: wrap;
}

.header-title::before {
  content: '';
  position: absolute;
  inset: -20px -40px;
  border-radius: 60px;
  background: radial-gradient(ellipse at center,
    rgba(6, 182, 212, 0.04) 0%,
    rgba(56, 189, 248, 0.02) 40%,
    rgba(192, 132, 252, 0.03) 70%,
    transparent 100%);
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.6s ease;
}

.header-title:hover::before {
  opacity: 1;
}

.title-char {
  display: inline-block;
  position: relative;
  font-family: 'Ma Shan Zheng', 'ZCOOL KuaiLe', 'Noto Serif SC', cursive, sans-serif;
  font-weight: 700;
  font-size: 68px;
  letter-spacing: 4px;
  color: #ffffff;
  opacity: 0;
  transform: translateY(40px) scale(0.6);
  animation: charRevealSpring 0.9s cubic-bezier(0.22, 0.61, 0.36, 1) forwards;
  transition: transform 0.5s cubic-bezier(0.16, 1, 0.3, 1),
              letter-spacing 0.5s cubic-bezier(0.16, 1, 0.3, 1),
              filter 0.5s cubic-bezier(0.16, 1, 0.3, 1),
              text-shadow 0.5s cubic-bezier(0.16, 1, 0.3, 1);
  will-change: transform;
  cursor: default;
}

.title-char::before {
  content: attr(data-char);
  position: absolute;
  top: 0;
  left: 0;
  color: transparent;
  background: linear-gradient(135deg,
    rgba(6, 182, 212, 0.5) 0%,
    rgba(56, 189, 248, 0.4) 25%,
    rgba(168, 85, 247, 0.5) 50%,
    rgba(236, 72, 153, 0.4) 75%,
    rgba(6, 182, 212, 0.45) 100%);
  background-clip: text;
  -webkit-background-clip: text;
  filter: blur(8px);
  opacity: 0;
  transition: opacity 0.5s cubic-bezier(0.16, 1, 0.3, 1),
              filter 0.5s cubic-bezier(0.16, 1, 0.3, 1);
  pointer-events: none;
  z-index: -1;
}

.title-char::selection,
.header-title::selection {
  color: #ffffff;
  background: rgba(6, 182, 212, 0.25);
}

@keyframes charRevealSpring {
  0% {
    opacity: 0;
    transform: translateY(40px) scale(0.6);
  }
  55% {
    opacity: 1;
    transform: translateY(-10px) scale(1.1);
  }
  75% {
    transform: translateY(4px) scale(0.97);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* ======== GSAP风格丝滑悬浮动画 ======== */

.header-title:hover .title-char {
  transform: translateY(-4px) scale(1.04);
  letter-spacing: 6px;
}

.header-title:hover {
  filter: drop-shadow(0 0 20px rgba(6, 182, 212, 0.2))
          drop-shadow(0 0 40px rgba(168, 85, 247, 0.15))
          drop-shadow(0 0 60px rgba(236, 72, 153, 0.1));
}

/* 单个字符悬浮 - 使用GSAP风格的power3.out曲线 */
.title-char:hover {
  transform: translateY(-10px) scale(1.12) !important;
  letter-spacing: 8px !important;
  text-shadow:
    0 0 20px rgba(6, 182, 212, 0.6),
    0 0 40px rgba(56, 189, 248, 0.4),
    0 0 60px rgba(168, 85, 247, 0.3),
    0 0 80px rgba(236, 72, 153, 0.2);
  filter: drop-shadow(0 0 8px rgba(6, 182, 212, 0.5))
          drop-shadow(0 0 20px rgba(168, 85, 247, 0.35));
}

.title-char:hover::before {
  opacity: 0.85;
  filter: blur(10px);
}

/* 相邻字符的联动效果 - 营造波浪感 */
.title-char:has(+ .title-char:hover),
.title-char:hover + .title-char {
  transform: translateY(-4px) scale(1.06) !important;
  letter-spacing: 6px !important;
  text-shadow:
    0 0 12px rgba(6, 182, 212, 0.35),
    0 0 24px rgba(168, 85, 247, 0.2);
}

/* 次相邻字符的轻微联动 */
.title-char:has(+ .title-char + .title-char:hover),
.title-char:hover + .title-char + .title-char {
  transform: translateY(-1px) scale(1.02) !important;
  text-shadow:
    0 0 8px rgba(6, 182, 212, 0.2);
}

/* 标题整体光晕层 */
.header-title::after {
  content: '';
  position: absolute;
  inset: -30px -50px;
  border-radius: 80px;
  background: radial-gradient(ellipse at center,
    rgba(6, 182, 212, 0.08) 0%,
    rgba(56, 189, 248, 0.05) 30%,
    rgba(168, 85, 247, 0.06) 50%,
    rgba(236, 72, 153, 0.04) 70%,
    transparent 100%);
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.6s cubic-bezier(0.16, 1, 0.3, 1);
  z-index: -2;
}

.header-title:hover::after {
  opacity: 1;
}

/* 光晕呼吸动画 */
@keyframes glowPulse {
  0%, 100% {
    opacity: 0.6;
  }
  50% {
    opacity: 1;
  }
}

.title-char:hover::before {
  animation: glowPulse 2s ease-in-out infinite;
}

.header-subtitle {
  font-size: 22px;
  color: #ffffff;
  font-weight: 600;
  letter-spacing: 4px;
  opacity: 1;
  text-transform: uppercase;
  text-shadow: none;
}

/* Main content */
.main-content {
  max-width: 1400px;
  margin: 0 auto;
  padding: 40px 24px;
  position: relative;
  z-index: 1;
}

/* Filter wrapper */
.filter-wrapper {
  opacity: 1;
  animation: filterSlideIn 0.8s ease-out 0.5s both;
}

@keyframes filterSlideIn {
  from {
    opacity: 0;
    transform: translateX(-60px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

/* 淡入动画 */
.fade-in {
  animation: fadeIn 0.6s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 120px 20px;
}

.loading-spinner {
  width: 80px;
  height: 80px;
  border: 5px solid rgba(96, 165, 250, 0.2);
  border-top-color: #60a5fa;
  border-right-color: #3b82f6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 24px;
  box-shadow: 0 0 30px rgba(96, 165, 250, 0.3);
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-text {
  font-size: 18px;
  color: #60a5fa;
  font-weight: 600;
  text-shadow: 0 0 20px rgba(96, 165, 250, 0.5);
}

.error-container {
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.98) 0%, rgba(248, 249, 252, 0.95) 100%);
  border-radius: 28px;
  padding: 56px 48px;
  text-align: center;
  box-shadow: 0 16px 48px rgba(15, 23, 42, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.95);
  max-width: 500px;
  margin: 80px auto;
  border: 2px solid rgba(96, 165, 250, 0.25);
}

.error-text {
  font-size: 18px;
  color: #dc2626;
  font-weight: 600;
  margin-bottom: 28px;
}

.retry-button {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border: none;
  padding: 14px 40px;
  border-radius: 28px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.4);
}

.retry-button:hover {
  transform: translateY(-4px) scale(1.05);
  box-shadow: 0 12px 32px rgba(59, 130, 246, 0.6);
}

.empty-container {
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.98) 0%, rgba(248, 249, 252, 0.95) 100%);
  border-radius: 28px;
  padding: 56px 48px;
  text-align: center;
  box-shadow: 0 16px 48px rgba(15, 23, 42, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.95);
  max-width: 500px;
  margin: 80px auto;
  border: 2px solid rgba(96, 165, 250, 0.25);
}

.empty-text {
  font-size: 20px;
  color: #475569;
  font-weight: 600;
  margin-bottom: 12px;
}

.empty-hint {
  font-size: 15px;
  color: #94a3b8;
}

.pets-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 28px;
  margin-top: 28px;
  min-height: 200px;
  position: relative;
}

/* Transition group animations */
.pets-list-enter-active,
.pets-list-leave-active {
  transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

.pets-list-enter-from {
  opacity: 0;
  transform: translateY(40px) scale(0.85);
}

.pets-list-leave-to {
  opacity: 0;
  transform: translateY(-30px) scale(0.85);
  position: absolute;
}

.pets-list-move {
  transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

.app-footer {
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(12px);
  padding: 36px 20px;
  text-align: center;
  margin-top: 60px;
  border-top: 1px solid rgba(96, 165, 250, 0.2);
  position: relative;
  z-index: 1;
  pointer-events: auto;
}

.footer-text {
  font-size: 15px;
  color: rgba(255, 255, 255, 0.75);
  font-weight: 500;
}

.admin-entry {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: 2px solid rgba(6, 182, 212, 0.4);
  background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  font-size: 18px;
  box-shadow: 0 6px 20px rgba(6, 182, 212, 0.35);
  position: relative;
  overflow: hidden;
}

.admin-entry::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
  transition: left 0.5s;
}

.admin-entry:hover::before {
  left: 100%;
}

.admin-entry:hover {
  background: linear-gradient(135deg, #0891b2 0%, #2563eb 100%);
  border-color: rgba(56, 189, 248, 0.6);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 8px 28px rgba(6, 182, 212, 0.5);
}

.admin-entry-icon {
  font-size: 18px;
  line-height: 1;
}

/* ======== 浮动按钮组 ======== */
.float-btn-group {
  position: fixed;
  bottom: 28px;
  right: 28px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  z-index: 9999;
}

/* ======== 浮动留言按钮 ======== */
.float-msg-btn {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: 2px solid rgba(6, 182, 212, 0.4);
  background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
  box-shadow: 0 8px 28px rgba(6, 182, 212, 0.45), 0 0 0 0 rgba(6, 182, 212, 0.4);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
  animation: floatPulse 2.5s ease-in-out infinite;
  position: relative;
  overflow: hidden;
}

.float-msg-btn::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
  transition: left 0.5s;
}

.float-msg-btn:hover::before {
  left: 100%;
}

.float-msg-btn:hover {
  transform: scale(1.12);
  box-shadow: 0 12px 36px rgba(6, 182, 212, 0.6), 0 0 0 8px rgba(6, 182, 212, 0.12);
  border-color: rgba(56, 189, 248, 0.6);
}

.float-msg-btn:active {
  transform: scale(0.95);
}

.float-msg-icon {
  font-size: 26px;
  line-height: 1;
  animation: iconBounce 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes floatPulse {
  0%, 100% {
    box-shadow: 0 8px 28px rgba(6, 182, 212, 0.45), 0 0 0 0 rgba(6, 182, 212, 0.4);
  }
  50% {
    box-shadow: 0 8px 28px rgba(6, 182, 212, 0.45), 0 0 0 12px rgba(6, 182, 212, 0);
  }
}

@keyframes iconBounce {
  0% { transform: scale(0); }
  60% { transform: scale(1.3); }
  100% { transform: scale(1); }
}

/* ======== 响应式适配 ======== */

@media (max-width: 1024px) {
  .header-title {
    font-size: 40px;
    letter-spacing: 6px;
  }

  .title-char {
    font-size: 52px;
  }

  .header-subtitle {
    font-size: 18px;
  }

  .pets-grid {
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 20px;
  }
}

@media (max-width: 768px) {
  .app-header {
    padding: 40px 16px 50px 16px;
  }

  .header-title {
    font-size: 28px;
    letter-spacing: 4px;
  }

  .title-char {
    font-size: 34px;
    letter-spacing: 2px;
  }

  .header-subtitle {
    font-size: 15px;
    letter-spacing: 2px;
  }

  .title-icon {
    width: 52px;
    height: 52px;
  }

  .main-content {
    padding: 24px 12px;
  }

  .pets-grid {
    grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
    gap: 14px;
    margin-top: 20px;
  }

  .float-btn-group {
    bottom: 16px;
    right: 16px;
    gap: 12px;
  }

  .float-msg-btn,
  .admin-entry {
    width: 48px;
    height: 48px;
  }

  .float-msg-icon {
    font-size: 22px;
  }

  .admin-entry-icon {
    font-size: 16px;
  }

  .app-footer {
    padding: 24px 16px;
    margin-top: 40px;
  }

  .footer-text {
    font-size: 13px;
  }

  .loading-container {
    padding: 80px 16px;
  }

  .loading-spinner {
    width: 56px;
    height: 56px;
  }

  .error-container,
  .empty-container {
    padding: 36px 24px;
    margin: 48px 16px;
    max-width: none;
  }
}

@media (max-width: 480px) {
  .app-header {
    padding: 28px 12px 36px 12px;
  }

  .header-title {
    font-size: 22px;
    letter-spacing: 2px;
  }

  .title-char {
    font-size: 26px;
    letter-spacing: 1px;
  }

  .header-subtitle {
    font-size: 13px;
  }

  .title-icon {
    width: 40px;
    height: 40px;
    margin-bottom: 4px;
  }

  .main-content {
    padding: 16px 8px;
  }

  .pets-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
    margin-top: 14px;
  }

  .loading-text {
    font-size: 15px;
  }

  .float-btn-group {
    bottom: 12px;
    right: 12px;
    gap: 10px;
  }

  .float-msg-btn,
  .admin-entry {
    width: 42px;
    height: 42px;
  }

  .app-footer {
    padding: 18px 12px;
    margin-top: 28px;
  }
}
</style>
