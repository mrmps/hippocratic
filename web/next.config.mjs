export default {
  devIndicators: false,
  async redirects() {
    return [{ source: '/signals.html', destination: '/', permanent: false }]
  },
  async headers() {
    return [{ source: '/:file*', headers: [{ key: 'Cache-Control', value: 'no-store' }] }]
  }
}
