import client from './client'

// 读取菜单排版配置
export function getMenuConfig() {
  return client.get('/menu/config')
}

// 保存菜单排版配置
export function saveMenuConfig(config) {
  return client.put('/menu/config', { config })
}

// 读取菜单介绍文案
export function getMenuIntro() {
  return client.get('/menu/intro')
}

// 保存菜单介绍文案
export function saveMenuIntro(intro) {
  return client.put('/menu/intro', { intro })
}
