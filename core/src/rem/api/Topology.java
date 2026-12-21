package rem.api;

import java.util.ArrayList;
import java.util.Arrays;

/** 输入为沿同一舞台轴有序排列的两组位置。只在加载谱面时求解。 */
public final class Topology {
    private Topology() {}
    public record Edge(int from,int to) {}
    public static Edge[] connect(double[] from,double[] to,boolean singleInput) {
        if(from.length==0 || to.length==0) return new Edge[0];
        boolean reverse=!singleInput && from.length>to.length;
        double[] a=reverse?to:from,b=reverse?from:to;
        int m=a.length,n=b.length,q=n/m;
        double[][] cost=new double[m+1][n+1];
        int[][] take=new int[m][n+1];
        for(var row:cost) Arrays.fill(row,Double.POSITIVE_INFINITY);
        cost[m][n]=0;
        for(int i=m-1;i>=0;i--) for(int j=n;j>=0;j--) {
            double sum=0;
            for(int k=0;k<=q+1 && j+k<=n;k++) {
                if(k>0) {
                    double dx=a[i]-b[j+k-1];
                    sum+=dx*dx;
                }
                if(k>=q && sum+cost[i+1][j+k]<cost[i][j]) {
                    cost[i][j]=sum+cost[i+1][j+k];
                    take[i][j]=k;
                }
            }
        }
        var edges=new ArrayList<Edge>(n);
        for(int i=0,j=0;i<m;i++) {
            int end=j+take[i][j];
            for(;j<end;j++) edges.add(reverse?new Edge(j,i):new Edge(i,j));
        }
        return edges.toArray(Edge[]::new);
    }
}
