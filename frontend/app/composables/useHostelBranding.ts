import { ref, watch, onMounted } from 'vue'

const institutionName = ref('')
const institutionShort = ref('')
const institutionLogo = ref('') // Optional custom image URL or base64
const hostelName = ref('')
const hostelLogo = ref('') // Optional custom hostel logo URL or base64
const hubLocation = ref('')

const selectedHostelId = ref('')
const availableHostels = ref<any[]>([])

let initialized = false

export const useHostelBranding = () => {
  if (import.meta.client && !initialized) {
    initialized = true
    try {
      const savedInst = localStorage.getItem('wq_institution_name')
      if (savedInst) institutionName.value = savedInst

      const savedInstLogo = localStorage.getItem('wq_institution_logo')
      if (savedInstLogo) institutionLogo.value = savedInstLogo

      const savedHostelId = localStorage.getItem('wq_selected_hostel_id')
      if (savedHostelId) selectedHostelId.value = savedHostelId

      const savedHostel = localStorage.getItem('wq_hostel_name')
      if (savedHostel) hostelName.value = savedHostel

      const savedHostelLogo = localStorage.getItem('wq_hostel_logo')
      if (savedHostelLogo) hostelLogo.value = savedHostelLogo

      const savedHub = localStorage.getItem('wq_hub_location')
      if (savedHub) hubLocation.value = savedHub
    } catch (e) {
      // Ignore storage errors
    }

    watch(selectedHostelId, (val) => {
      try {
        localStorage.setItem('wq_selected_hostel_id', val)
      } catch (e) {}
    })

    watch(institutionName, (val) => {
      try {
        localStorage.setItem('wq_institution_name', val)
      } catch (e) {}
    })

    watch(institutionLogo, (val) => {
      try {
        localStorage.setItem('wq_institution_logo', val)
      } catch (e) {}
    })

    watch(hostelName, (val) => {
      try {
        localStorage.setItem('wq_hostel_name', val)
      } catch (e) {}
    })

    watch(hostelLogo, (val) => {
      try {
        localStorage.setItem('wq_hostel_logo', val)
      } catch (e) {}
    })

    watch(hubLocation, (val) => {
      try {
        localStorage.setItem('wq_hub_location', val)
      } catch (e) {}
    })
  }

  const selectHostel = (id: string, name?: string) => {
    selectedHostelId.value = id
    if (name) {
      hostelName.value = name
    } else {
      const found = availableHostels.value.find(h => h.id === id)
      if (found) hostelName.value = found.name
    }
  }

  const fetchAvailableHostels = async (apiBase?: string) => {
    try {
      const base = apiBase || (useRuntimeConfig().public?.apiBaseUrl || 'http://localhost:8000')
      const data: any = await $fetch(`${base}/api/auth/hostels`)
      if (Array.isArray(data) && data.length > 0) {
        availableHostels.value = data
        // Ensure selected hostel name matches
        const current = data.find((h: any) => h.id === selectedHostelId.value)
        if (current) {
          hostelName.value = current.name
        } else if (!selectedHostelId.value && data[0]) {
          selectedHostelId.value = data[0].id
          hostelName.value = data[0].name
        }
      }
    } catch (err) {
      console.warn('Could not fetch available hostels from backend:', err)
    }
  }

  const setBranding = (
    inst?: string,
    hostel?: string,
    instLogo?: string,
    hLogo?: string,
    hub?: string
  ) => {
    if (inst) institutionName.value = inst
    if (hostel) hostelName.value = hostel
    if (instLogo !== undefined) institutionLogo.value = instLogo
    if (hLogo !== undefined) hostelLogo.value = hLogo
    if (hub) hubLocation.value = hub
  }

  const fetchBranding = async (apiBase?: string) => {
    try {
      const base = apiBase || (useRuntimeConfig().public?.apiBaseUrl || 'http://localhost:8000')
      const data: any = await $fetch(`${base}/api/auth/branding`)
      if (data) {
        if (data.institution_name) institutionName.value = data.institution_name
        if (data.institution_logo) institutionLogo.value = data.institution_logo
        if (data.hostel_logo) hostelLogo.value = data.hostel_logo
      }
    } catch (err) {
      // Fall back gracefully to local storage
    }
  }

  const syncBrandingToBackend = async (adminPin?: string, apiBase?: string) => {
    if (!adminPin) return
    try {
      const base = apiBase || (useRuntimeConfig().public?.apiBaseUrl || 'http://localhost:8000')
      await $fetch(`${base}/api/admin/settings`, {
        method: 'POST',
        headers: { 'X-Admin-PIN': adminPin },
        body: {
          institution_name: institutionName.value,
          institution_logo: institutionLogo.value,
          hostel_logo: hostelLogo.value
        }
      })
    } catch (err) {
      console.warn('Could not sync branding to database:', err)
    }
  }

  const resetDefaults = () => {
    institutionName.value = ''
    institutionShort.value = ''
    institutionLogo.value = ''
    hostelName.value = ''
    selectedHostelId.value = ''
    hostelLogo.value = ''
    hubLocation.value = ''
  }

  return {
    institutionName,
    institutionShort,
    institutionLogo,
    hostelName,
    selectedHostelId,
    availableHostels,
    hostelLogo,
    hubLocation,
    selectHostel,
    fetchAvailableHostels,
    fetchBranding,
    syncBrandingToBackend,
    setBranding,
    resetDefaults
  }
}

