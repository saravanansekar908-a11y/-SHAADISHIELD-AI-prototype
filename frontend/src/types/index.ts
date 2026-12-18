export interface Organizer {
  id: number
  organizer_code: string
  full_name: string
  email: string
  phone?: string
  company_name?: string
  role: 'ORGANIZER'
  created_at?: string
}

export interface ScheduleItem {
  time: string
  title: string
  location: string
  description: string
}

export interface EventStats {
  total_invitations: number
  confirmed_registrations: number
  total_attendees: number
  checked_in_attendees: number
  total_seats: number
  available_seats: number
  allocated_seats: number
  total_announcements: number
  online_guests: number
}

export interface WeatherInfo {
  condition: string | null
  temp_c: number | null
  humidity: number | null
  wind_kph: number | null
  notes?: string | null
  source?: string | null
  updated_at?: string | null
}

export interface WeddingEvent {
  id: number
  event_code: string
  organizer_id: number
  event_name: string
  bride_name: string
  groom_name: string
  event_date: string
  event_time: string
  venue_name: string
  venue_address: string
  total_capacity: number
  num_tables: number
  seats_per_table: number
  description: string
  qr_token: string
  registration_url: string
  qr_image_url: string
  schedule: ScheduleItem[]
  is_demo: boolean
  weather: WeatherInfo
  stats: EventStats
  created_at?: string
}

export interface SeatDetail {
  assignment_id: number
  seat_id: number
  seat_code: string
  seat_number: number
  table_id: number
  table_number: number
  table_label: string
  zone: string
  occupant_name: string
  seat_status: string
  assigned_by: string
  assigned_at?: string
}

export interface GuestSeating {
  table_number: string
  table_labels: string[]
  seat_numbers: string
  seat_codes: string[]
  seats_detail: SeatDetail[]
}

export interface Guest {
  id: number
  event_id: number
  full_name: string
  mobile_number: string
  attendee_count: number
  family_details: string
  preferred_language: string
  status: 'INVITED' | 'CONFIRMED' | 'CHECKED_IN' | 'CANCELLED'
  is_demo: boolean
  registered_at?: string
  checked_in_at?: string
  members: Array<{ id: number; member_name: string; member_order: number; is_primary: boolean }>
  seating: GuestSeating
}

export interface TranscriptionInfo {
  id?: number
  text: string
  language: string
  provider: string
  is_demo: boolean
  status: string
  updated_at?: string
}

export interface VoiceMessageInfo {
  id: number
  title: string
  audio_url: string
  duration_seconds: number
  source_language: string
  storage_provider: string
  created_at?: string
  transcription?: TranscriptionInfo | null
}

export interface TranslationEntry {
  translated_text: string
  provider: string
  is_demo: boolean
}

export interface AnnouncementItem {
  id: number
  notification_id?: number
  title: string
  message_template?: string
  message?: string
  original_template?: string
  message_type: 'TEXT' | 'WELCOME' | 'VOICE' | 'WEATHER'
  source_language: string
  is_personalized: boolean
  weather_meta?: Record<string, any> | null
  status?: string
  read_at?: string | null
  created_at?: string
  voice_message?: VoiceMessageInfo | null
  translations: Record<string, TranslationEntry>
  delivery_stats?: {
    CREATED: number
    QUEUED: number
    DELIVERED: number
    READ: number
    FAILED: number
    total: number
  }
}

export interface SeatLayoutSeat {
  id: number
  seat_number: number
  seat_code: string
  status: 'AVAILABLE' | 'RESERVED' | 'OCCUPIED'
  assignment_id: number | null
  guest_id: number | null
  guest_name: string | null
  occupant_name: string | null
  assigned_by: string | null
}

export interface SeatLayoutTable {
  id: number
  table_number: number
  table_label: string
  zone: string
  capacity: number
  available: number
  reserved: number
  occupied: number
  occupancy_pct: number
  seats: SeatLayoutSeat[]
}
