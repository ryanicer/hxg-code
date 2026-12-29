// 获取完整的媒体文件URL
export function getFullMediaUrl(path: string): string {
  if (!path) return ''
  
  // 完整 URL 直接返回
  if (/^(https?:)?\/\//.test(path)) return path
  
  // 基础 URL：优先 VITE_MEDIA_URL，否则 VITE_API_URL + '/media'
  const mediaEnv = import.meta.env.VITE_MEDIA_URL
  const apiEnv = import.meta.env.VITE_API_URL
  const base = mediaEnv
    ? mediaEnv.replace(/\/$/, '')
    : `${apiEnv.replace(/\/$/, '')}/media`
  
  // 去除所有 media 前缀和多余斜杠
  const rel = path.replace(/^\/*media\/*/, '')
  return `${base}/${rel}`
}
