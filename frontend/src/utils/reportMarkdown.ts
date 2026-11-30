import type { ReviewReportContent } from '../api/client'

const DECISION_TEXT: Record<string, string> = {
  approved: '已采纳',
  rejected: '已驳回',
}

function listOrDash(items: string[]): string {
  if (!items.length) return '- （暂无）'
  return items.map((item) => `  - ${item}`).join('\n')
}

function planLines(items: { id: number; title: string }[]): string {
  if (!items.length) return '- （暂无已确认方案）'
  return items.map((item) => `- #${item.id} ${item.title}`).join('\n')
}

function reportTime(value: string | null): string {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

export function buildReportMarkdown(content: ReviewReportContent): string {
  const p = content.performance_review
  const d = content.diagnosis_summary
  const a = content.assets_summary
  const ad = content.ad_experiment

  const comparisonTable = [
    '| 指标 | 目标 | 实际 | 偏差 | 结论 |',
    '| --- | --- | --- | --- | --- |',
    ...p.comparison.map(
      (row) => `| ${row.metric} | ${row.target} | ${row.actual} | ${row.diff} | ${row.status} |`,
    ),
  ].join('\n')

  const adTable = ad.records.length
    ? [
        '| 建议 | 决策 | 审批人 | 审批时间 | 备注 |',
        '| --- | --- | --- | --- | --- |',
        ...ad.records.map(
          (row) =>
            `| #${row.id} | ${DECISION_TEXT[row.decision] ?? row.decision} | ${
              row.reviewer ?? '-'
            } | ${reportTime(row.reviewed_at)} | ${row.remark ?? '-'} |`,
        ),
      ].join('\n')
    : '- （本期没有已审批的投放建议）'

  const assetsLines = [
    `- 已采纳主图方案（${a.image_plans.length} 组）`,
    planLines(a.image_plans).replace(/^-/gm, '  -'),
    `- 已选定短视频脚本（${a.video_scripts.length} 套）`,
    planLines(a.video_scripts).replace(/^-/gm, '  -'),
    `- 优质素材（${a.approved_assets.length} 个，仅已审核通过且未归档）`,
    a.approved_assets.length
      ? a.approved_assets
          .map(
            (asset) =>
              `  - 素材 #${asset.asset_id}${asset.tags.length ? `（标签：${asset.tags.join(' / ')}）` : ''}`,
          )
          .join('\n')
      : '  - （暂无）',
  ].join('\n')

  const actions = p.action_items.length
    ? p.action_items.map((item, index) => `${index + 1}. ${item}`).join('\n')
    : '- （本期没有生成行动项）'

  return [
    '## 一、单品全景',
    `- 商品：${content.overview.product_name}（${content.overview.category}）`,
    `- 售价：${content.overview.price}`,
    `- 主推 SKU：${content.overview.main_sku}`,
    `- 对标竞品：${content.overview.competitor_summary}`,
    '',
    '## 二、智能诊断总结',
    `- 目标客群：${d.audience}`,
    `- 核心卖点：\n${listOrDash(d.selling_points)}`,
    `- 转化卡点：\n${listOrDash(d.blockers)}`,
    `- 价格竞争力：${d.price_competitiveness}`,
    '',
    '## 三、视觉与内容资产',
    assetsLines,
    '',
    '## 四、投放实验记录',
    `本期共 ${ad.records.length} 条审批记录：采纳 ${ad.approved_count} 条、驳回 ${ad.rejected_count} 条。`,
    '',
    adTable,
    '',
    '## 五、经营复盘（目标 vs 实际）',
    `周期：${p.period_note}｜曝光 ${p.metrics.impressions}｜点击 ${p.metrics.clicks}｜转化 ${p.metrics.conversions}｜ROI ${p.metrics.roi}`,
    '',
    comparisonTable,
    '',
    `**归因**：${p.attribution}`,
    '',
    '**下一步行动项**',
    actions,
  ].join('\n')
}
