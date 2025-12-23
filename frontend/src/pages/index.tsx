// 首页路由
import React, { useEffect } from 'react'
import Link from 'next/link'

const HomePage: React.FC = () => {
  useEffect(() => {
    // 默认跳转到训练页面
    if (typeof window !== 'undefined') {
      window.location.replace('/TrainingPage')
    }
  }, [])

  return (
    <div style={{ padding: 24 }}>
      <h1>MS-SWIFT 前端</h1>
      <p>正在跳转到训练页面...</p>
      <p>
        如未自动跳转，请点击
        <Link href="/TrainingPage">进入训练页面</Link>
      </p>
    </div>
  )
}

export default HomePage

