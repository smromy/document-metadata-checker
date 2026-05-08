export default function MetadataTable({ metadata }) {
  const LABELS = {
    file_name:           'File Name',
    file_size:           'File Size',
    file_type:           'File Type',
    pdf_version:         'PDF Version',
    created_date:        'Created',
    modified_date:       'Last Modified',
    author:              'Author',
    creator:             'Creator',
    producer:            'Producer',
    title:               'Title',
    subject:             'Subject',
    page_count:          'Page Count',
    encrypted:           'Encrypted',
    incremental_updates: 'Incremental Updates',
    xmp_present:         'XMP Metadata Present',
    xmp_date_mismatch:   'XMP / DocInfo Date Mismatch',
    width:               'Width (px)',
    height:              'Height (px)',
    camera_make:         'Camera Make',
    camera_model:        'Camera Model',
    software:            'Software',
    has_gps:             'GPS Data',
    last_modified_by:    'Last Modified By',
    revision:            'Revision',
  }

  const formatValue = (key, val) => {
    if (val === null || val === undefined || val === '') return <span className="text-slate-400">—</span>
    if (typeof val === 'boolean') {
      return val
        ? <span className="text-amber-600 font-medium">Yes</span>
        : <span className="text-slate-400">No</span>
    }
    if (key === 'file_size') return `${(val / 1024).toFixed(1)} KB`
    return String(val)
  }

  const rows = Object.entries(metadata).filter(([k]) => k in LABELS)

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
      <table className="min-w-full text-sm divide-y divide-slate-100">
        <tbody className="divide-y divide-slate-100 bg-white">
          {rows.map(([key, val]) => (
            <tr key={key} className="hover:bg-slate-50 transition-colors">
              <td className="px-4 py-2.5 font-medium text-slate-500 whitespace-nowrap w-48">
                {LABELS[key]}
              </td>
              <td className="px-4 py-2.5 text-slate-700 break-all">
                {formatValue(key, val)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
