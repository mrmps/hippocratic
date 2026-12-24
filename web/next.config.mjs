export default {
  devIndicators: false,
  async redirects() {
    return [
      { source: '/id.html', destination: '/?view=ids', permanent: false },
      { source: '/:page(clinical|signals|index).html', destination: '/', permanent: false }
    ]
  },
  async headers() {
    return [{ source: '/:file*', headers: [{ key: 'Cache-Control', value: 'no-store' }] }]
  }
}
