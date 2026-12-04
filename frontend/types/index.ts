export interface User {
  id: string
  email: string
  full_name?: string | null
  is_active: boolean
  is_verified: boolean
  created_at: string
}

export interface CareerProfile {
  id: string
  user_id: string
  full_name?: string | null
  phone?: string | null
  location?: string | null
  summary?: string | null
  education: any[]
  skills: string[]
  programming_languages: string[]
  frameworks: string[]
  projects: any[]
  work_experience: any[]
  internships: any[]
  certifications: string[]
  preferred_job_titles: string[]
  target_industries: string[]
  preferred_locations: string[]
  remote_preference?: string | null
  employment_type?: string | null
  experience_level?: string | null
  salary_expectation?: number | null
  work_authorization?: string | null
  excluded_roles: string[]
  excluded_companies: string[]
  created_at: string
  updated_at: string
}

export interface CareerPreference {
  id: string
  user_id: string
  preferred_job_titles: string[]
  target_industries: string[]
  preferred_locations: string[]
  remote_preference?: string | null
  employment_type?: string | null
  experience_level?: string | null
  min_salary?: number | null
  max_salary?: number | null
  work_authorization?: string | null
  excluded_roles: string[]
  excluded_companies: string[]
  preferred_sources: string[]
  min_match_score: number
  email_notifications: boolean
  in_app_notifications: boolean
  created_at: string
  updated_at: string
}

export interface Opportunity {
  id: string
  source_id?: string | null
  title: string
  company: string
  company_website?: string | null
  description: string
  required_skills: string[]
  preferred_skills: string[]
  education_requirements?: string | null
  experience_requirements?: string | null
  location: string
  work_mode: string
  employment_type: string
  salary_range?: string | null
  posted_date?: string | null
  last_verified_date?: string | null
  application_deadline?: string | null
  source_platform: string
  original_application_url: string
  match_score?: number
  match_explanation?: string | null
  freshness_status?: string | null
  is_duplicate: boolean
  created_at: string
}
