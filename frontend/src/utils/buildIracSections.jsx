export function buildIracSections(report) {
  const { facts, issue, rule, application, conclusion } = report;

  return [
    {
      id: 'fact',
      badge: 'Fact',
      title: '사실관계',
      subtitle: '사용자 사건의 사실관계 요약',
      content: (
        <>
          <p>{facts.summary}</p>
          <ul className="fact-timeline">
            {(facts.structured_facts ?? []).map((fact, idx) => (
              <li key={idx} className="fact-timeline-item">
                <span className="fact-timeline-dot" />
                <span className="fact-timeline-text">{fact}</span>
              </li>
            ))}
          </ul>
        </>
      ),
    },
    {
      id: 'issue',
      badge: 'Issue',
      title: '법적 쟁점',
      subtitle: '본 사건의 핵심 법률 문제',
      content: (
        <>
          <p className="content-subhead">{issue.issue_title}</p>
          <p>{issue.issue_description}</p>
        </>
      ),
    },
    {
      id: 'rule',
      badge: 'Rule',
      title: '적용 법리',
      subtitle: '관련 판례 법리 및 공통 판단 기준',
      content: (
        <>
          <p className="content-subhead">인정 판례 법리</p>
          <p>{rule.win_precedent_rule}</p>
          <p className="content-subhead">불인정 판례 법리</p>
          <p>{rule.loss_precedent_rule}</p>
          <p className="content-subhead">공통 판단 기준</p>
          <p>{rule.common_legal_standard}</p>
          <div className="rule-grid">
            <div className="rule-col rule-col-win">
              <p className="rule-col-title">인정 판례 법리</p>
              <p>{rule.win_precedent_rule}</p>
            </div>
            <div className="rule-col rule-col-loss">
              <p className="rule-col-title">불인정 판례 법리</p>
              <p>{rule.loss_precedent_rule}</p>
            </div>
          </div>
        </>
      ),
    },
    {
      id: 'application',
      badge: 'Application',
      title: '법리 적용',
      subtitle: '사실관계에 대한 법리 적용 분석',
      content: (
        <>
          <p>{application.win_precedent_comparison}</p>
          <p>{application.loss_precedent_comparison}</p>
          <div className="factors-grid">
            <div className="factors-col factors-col-favorable">
              <p className="factors-col-title">유리한 요소</p>
              <ul>
                {application.favorable_factors.map((factor, idx) => (
                  <li key={idx}>{factor}</li>
                ))}
              </ul>
            </div>
            <div className="factors-col factors-col-unfavorable">
              <p className="factors-col-title">불리한 요소</p>
              <ul>
                {application.unfavorable_factors.map((factor, idx) => (
                  <li key={idx}>{factor}</li>
                ))}
              </ul>
            </div>
          </div>
          <p>{application.legal_application}</p>
        </>
      ),
    },
    {
      id: 'conclusion',
      badge: 'Conclusion',
      title: '결론 및 전략',
      subtitle: '예상 결과 및 소송 전략 제언',
      content: (
        <>
          <p>{conclusion.expected_result}</p>
          <p>{conclusion.reasoning}</p>
          <p className="content-subhead">전략</p>
          <ol className="strategy-steps">
            {conclusion.strategies.map((strategy, idx) => (
              <li key={idx} className="strategy-step">
                <span className="strategy-step-num">{idx + 1}.</span>
                <span className="strategy-step-text">{strategy}</span>
              </li>
            ))}
          </ol>
        </>
      ),
    },
  ];
}
