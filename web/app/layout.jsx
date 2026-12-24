import "../arene/theme.css"
import "../generated/arene.css"
import './theme.css'

export const metadata = {title: 'Hippocratic · Clinical type review'}
export default function Layout({children}) {
  return <html lang="en"><body>{children}</body></html>
}
