import { defineStore } from 'pinia'
import { getUserInfo } from '../api'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || '{}')
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    username: (state) => state.user.username || '',
    realName: (state) => state.user.real_name || '',
    role: (state) => state.user.role || ''
  },
  actions: {
    setToken(token) {
      this.token = token
      localStorage.setItem('token', token)
    },
    setUser(user) {
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
    },
    async fetchUserInfo() {
      const res = await getUserInfo()
      this.setUser(res.data)
    },
    logout() {
      this.token = ''
      this.user = {}
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
