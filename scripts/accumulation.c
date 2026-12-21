// Model the cost in accuracy of rounding a running sum every 32 products.
// The model inputs and products are FP32 in both branches.
#include <stddef.h>
void matvec(size_t rows,size_t cols,const float *w,const float *x,float *y,int half){
    for(size_t i=0;i<rows;i++){
        float s=0;
        for(size_t k=0;k<cols;k+=32){
            for(size_t a=0;a<32;a++)s+=w[i*cols+k+a]*x[k+a];
            if(half){
                volatile _Float16 partial=(_Float16)s;
                s=(float)partial;
            }
        }
        y[i]=s;
    }
}
