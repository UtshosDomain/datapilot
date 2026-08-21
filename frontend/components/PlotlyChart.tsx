import React, { useMemo } from 'react';

interface PlotlyData {
  x?: any[];
  y?: any[];
  type?: string;
  mode?: string;
  name?: string;
  marker?: Record<string, any>;
  [key: string]: any;
}

interface PlotlyLayout {
  title?: string | { text?: string };
  xaxis?: Record<string, any>;
  yaxis?: Record<string, any>;
  height?: number;
  [key: string]: any;
}

interface ChartSpec {
  type?: string;
  title?: string;
  data?: PlotlyData[];
  layout?: PlotlyLayout;
}

interface PlotlyChartProps {
  spec: ChartSpec;
  className?: string;
}

/**
 * PlotlyChart component for displaying interactive visualizations
 * Uses plotly.js via dynamic import to avoid large bundle size
 */
export const PlotlyChart: React.FC<PlotlyChartProps> = ({ spec, className = '' }) => {
  const containerRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    if (!containerRef.current || !spec.data) return;

    // Dynamically import the pre-bundled plotly dist (avoids webpack
    // polyfill issues from the plotly.js source tree).
    import('plotly.js-dist-min').then((Plotly) => {
      const data = (spec.data || []) as unknown as Plotly.Data[];
      // Dark-theme defaults; explicit backend layout values take precedence.
      const darkDefaults = {
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        font: { color: '#cbd5e1', family: 'Inter, sans-serif' },
        xaxis: { gridcolor: 'rgba(255,255,255,0.08)', zerolinecolor: 'rgba(255,255,255,0.15)' },
        yaxis: { gridcolor: 'rgba(255,255,255,0.08)', zerolinecolor: 'rgba(255,255,255,0.15)' },
      };
      const layout = {
        margin: { l: 50, r: 50, t: 60, b: 50 },
        ...darkDefaults,
        ...spec.layout,
        ...(spec.layout?.xaxis ? { xaxis: { ...darkDefaults.xaxis, ...spec.layout.xaxis } } : {}),
        ...(spec.layout?.yaxis ? { yaxis: { ...darkDefaults.yaxis, ...spec.layout.yaxis } } : {}),
      } as unknown as Partial<Plotly.Layout>;

      Plotly.newPlot(containerRef.current!, data, layout, { responsive: true });

      return () => {
        if (containerRef.current) {
          Plotly.purge(containerRef.current);
        }
      };
    });
  }, [spec]);

  return (
    <div
      ref={containerRef}
      className={className}
      style={{
        width: '100%',
        height: (spec.layout?.height || 400) + 'px',
        minHeight: '300px',
      }}
    />
  );
};

export default PlotlyChart;
