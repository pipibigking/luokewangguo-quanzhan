export interface PetStats {
  total?: number
  hp?: number
  atk?: number
  matk?: number
  def?: number
  mdef?: number
  spd?: number
}

export interface Pet {
  id: number
  name: string
  group: string
  image_url: string
  price: number
  attributes: string[]
  description: string
  stage: string
  season?: string
  dex_number?: string
  source_url?: string
  portrait_url?: string
  stats?: PetStats
  height_weight?: string
  star_value?: number
  review_price?: number
  egg_group?: string
  category?: string
  trait_name?: string
  trait_desc?: string
  egg_image?: string
  trait_icon?: string
  is_active: boolean
  sort_order: number
}

export interface FilterOptions {
  group: string | null
  search: string
  sortBy: string
  sortOrder: 'asc' | 'desc'
  attribute: string | null
  season: string | null
  category: string | null
  stage: string | null
  statKey?: string
}

export interface Announcement {
  id: number
  content: string
  updated_at: string
}

export interface Message {
  id: number
  nickname: string
  content: string
  avatar_index: number
  is_read: boolean
  has_reply: boolean
  reply_count: number
  created_at: string
}

export interface MessageReply {
  id: number
  message_id: number
  parent_reply_id: number
  content: string
  admin_user: string
  nickname: string
  avatar_url: string
  created_at: string
}