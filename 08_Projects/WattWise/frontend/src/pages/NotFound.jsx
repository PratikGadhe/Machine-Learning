import { Link } from 'react-router'

import { PageHeader } from '../components/ui.jsx'

export default function NotFound() {
  return (
    <>
      <PageHeader title="Page not found" />
      <Link className="text-blue-700 underline" to="/">
        Go to the dashboard
      </Link>
    </>
  )
}
