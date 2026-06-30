import './style.css'
import { addRoute, render } from './router'
import { dashboardPage } from './pages/dashboard'
import { catalogPage } from './pages/catalog'
import { datasetDetailPage } from './pages/dataset-detail'
import { layersPage } from './pages/layers'
import { backupPage } from './pages/backup'

addRoute('/', dashboardPage)
addRoute('/catalog', catalogPage)
addRoute('/catalog/:id', datasetDetailPage)
addRoute('/layers', layersPage)
addRoute('/backup', backupPage)

render()
