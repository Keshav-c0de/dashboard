<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import JsonTree from './components/JsonTree.vue'

type AnalyzePayload = {
  name: string
  website: string
}

type StatusResponse = {
  company_name?: string
  website?: string
  status: string
  is_complete: boolean
  summary?: string | null
  report?: unknown
  error?: string
}

type CompanyRow = {
  id: number
  name: string
  website: string
  summary: string | null
  report: unknown
}

const API_BASE = 'http://127.0.0.1:8000'

const form = ref<AnalyzePayload>({
  name: '',
  website: '',
})
const activeJobId = ref('')
const activeStatus = ref<StatusResponse | null>(null)
const companies = ref<CompanyRow[]>([])
const loading = ref(false)
const loadingCompanies = ref(false)
const errorMessage = ref('')

let pollHandle: number | null = null

const completionPercent = computed(() => {
  const status = activeStatus.value?.status ?? ''
  if (status === 'Starting') return 20
  if (status === 'Researching Website') return 55
  if (status === 'Finalizing ICP Report') return 82
  if (status === 'Complete') return 100
  return activeJobId.value ? 30 : 0
})

const stopPolling = () => {
  if (pollHandle !== null) {
    window.clearInterval(pollHandle)
    pollHandle = null
  }
}

const normalizeWebsite = (raw: string): string => {
  const trimmed = raw.trim()
  if (!trimmed) return trimmed
  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) return trimmed
  return `https://${trimmed}`
}

const fetchCompanies = async () => {
  loadingCompanies.value = true
  try {
    const res = await fetch(`${API_BASE}/companies`)
    if (!res.ok) throw new Error('Could not fetch saved companies')
    companies.value = (await res.json()) as CompanyRow[]
  } catch (error) {
    console.error(error)
  } finally {
    loadingCompanies.value = false
  }
}

const pollStatus = async () => {
  if (!activeJobId.value) return
  const res = await fetch(`${API_BASE}/status/${activeJobId.value}`)
  const data = (await res.json()) as StatusResponse

  if (data.error) {
    errorMessage.value = data.error
    stopPolling()
    return
  }

  activeStatus.value = data

  if (data.is_complete) {
    stopPolling()
    await fetchCompanies()
  }
}

const startAnalysis = async () => {
  loading.value = true
  errorMessage.value = ''
  activeStatus.value = null
  stopPolling()

  try {
    const payload: AnalyzePayload = {
      name: form.value.name.trim(),
      website: normalizeWebsite(form.value.website),
    }

    const res = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })

    if (!res.ok) {
      throw new Error('Could not start analysis request')
    }

    const result = (await res.json()) as { job_id: string }
    activeJobId.value = result.job_id

    await pollStatus()
    pollHandle = window.setInterval(pollStatus, 2500)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Unknown request failure'
  } finally {
    loading.value = false
  }
}

onMounted(fetchCompanies)
onUnmounted(stopPolling)
</script>

<template>
  <div class="page-shell">
    <div class="ambient ambient-one"></div>
    <div class="ambient ambient-two"></div>

    <header class="hero">
      <p class="eyebrow">ICP automation engine</p>
      <h1>Revenue Radar</h1>
      <p class="subtitle">
        Launch a full company intelligence report by providing only the company name and website.
      </p>
    </header>

    <main class="dashboard-grid">
      <section class="panel intake-panel">
        <h2>Analyze Company</h2>
        <p class="panel-note">Input is intentionally minimal for speed.</p>

        <form class="intake-form" @submit.prevent="startAnalysis">
          <label>
            Company Name
            <input v-model="form.name" type="text" placeholder="Acme Labs" required />
          </label>

          <label>
            Website
            <input v-model="form.website" type="text" placeholder="acme.com" required />
          </label>

          <button type="submit" :disabled="loading">
            {{ loading ? 'Starting Analysis...' : 'Run Analysis' }}
          </button>
        </form>

        <p v-if="errorMessage" class="error-text">{{ errorMessage }}</p>
      </section>

      <section class="panel live-panel">
        <h2>Live Analysis Status</h2>

        <div class="progress-wrap">
          <div class="progress-meta">
            <span>Status</span>
            <strong>{{ activeStatus?.status ?? 'Idle' }}</strong>
          </div>
          <div class="progress-track">
            <div class="progress-fill" :style="{ width: `${completionPercent}%` }"></div>
          </div>
        </div>

        <div class="meta-grid">
          <div class="meta-item">
            <span>Job ID</span>
            <strong>{{ activeJobId || 'Not started' }}</strong>
          </div>
          <div class="meta-item">
            <span>Company</span>
            <strong>{{ activeStatus?.company_name ?? '-' }}</strong>
          </div>
          <div class="meta-item">
            <span>Website</span>
            <strong>{{ activeStatus?.website ?? '-' }}</strong>
          </div>
          <div class="meta-item">
            <span>Completion</span>
            <strong>{{ completionPercent }}%</strong>
          </div>
        </div>

        <div v-if="activeStatus?.summary" class="result-card">
          <h3>Executive Summary</h3>
          <p>{{ activeStatus.summary }}</p>
        </div>

        <div v-if="activeStatus?.report" class="result-card">
          <h3>ICP Report (All Fields)</h3>
          <JsonTree :data="activeStatus.report" />
        </div>
      </section>

      <section class="panel history-panel">
        <div class="history-header">
          <h2>Saved Company Reports</h2>
          <button class="refresh-btn" @click="fetchCompanies" :disabled="loadingCompanies">
            {{ loadingCompanies ? 'Refreshing...' : 'Refresh' }}
          </button>
        </div>

        <div v-if="!companies.length" class="empty-state">
          No reports saved yet. Run your first analysis above.
        </div>

        <div v-for="item in companies" v-else :key="item.id" class="history-card">
          <div class="history-headline">
            <h3>{{ item.name }}</h3>
            <a :href="item.website" target="_blank" rel="noreferrer">{{ item.website }}</a>
          </div>

          <p v-if="item.summary" class="history-summary">{{ item.summary }}</p>

          <div class="history-report">
            <JsonTree :data="item.report" />
          </div>
        </div>
      </section>
    </main>
  </div>
</template>
